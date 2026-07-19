/**
 * @file include/net/net.h
 * @brief Network stack preparation — interfaces and type definitions for Stage 9
 *
 * This header defines the abstract networking interfaces that the
 * full TCP/IP stack (Stage 9) will implement. Defining these types
 * early allows other subsystems to be written with networking hooks
 * in place.
 *
 * Networking Stack Architecture (Stage 9):
 *
 *   Application (sockets)
 *       │
 *   BSD Socket API  ── sys/socket.c
 *       │
 *   TCP / UDP       ── net/tcp.c, net/udp.c
 *       │
 *   IPv4            ── net/ipv4.c
 *       │
 *   ARP             ── net/arp.c
 *       │
 *   Ethernet        ── net/ethernet.c
 *       │
 *   NIC Driver      ── drivers/net/virtio_net.c, rtl8139.c
 *       │
 *   Hardware
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef NET_NET_H
#define NET_NET_H

#include <kernel/types.h>

/* ==========================================================================
 * Network Address Types
 * ========================================================================== */

/** IPv4 address (network byte order) */
typedef uint32_t ipv4_addr_t;

/** IPv6 address (16 bytes, network byte order) */
typedef struct {
    uint8_t bytes[16];
} ipv6_addr_t;

/** MAC address (6 bytes) */
typedef struct {
    uint8_t bytes[6];
} PACKED mac_addr_t;

/** Well-known IPv4 addresses */
#define IPV4_ANY        ((ipv4_addr_t)0x00000000)   /**< 0.0.0.0 */
#define IPV4_BROADCAST  ((ipv4_addr_t)0xFFFFFFFF)   /**< 255.255.255.255 */
#define IPV4_LOOPBACK   ((ipv4_addr_t)0x0100007F)   /**< 127.0.0.1 (LE) */

/* Byte-order conversion macros (host ↔ network) */
#define HTONS(x)  ((uint16_t)(((x) >> 8) | ((x) << 8)))
#define NTOHS(x)  HTONS(x)
#define HTONL(x)  (((x) >> 24) | (((x) >> 8) & 0xFF00) | \
                   (((x) << 8) & 0xFF0000) | ((x) << 24))
#define NTOHL(x)  HTONL(x)

/* ==========================================================================
 * Ethernet Frame Types (EtherType)
 * ========================================================================== */

#define ETHERTYPE_IPv4  0x0800   /**< Internet Protocol v4 */
#define ETHERTYPE_ARP   0x0806   /**< Address Resolution Protocol */
#define ETHERTYPE_IPv6  0x86DD   /**< Internet Protocol v6 */
#define ETHERTYPE_VLAN  0x8100   /**< 802.1Q VLAN tag */

/** Ethernet frame header */
typedef struct {
    mac_addr_t  dst;        /**< Destination MAC */
    mac_addr_t  src;        /**< Source MAC */
    uint16_t    ethertype;  /**< EtherType (network byte order) */
} PACKED eth_header_t;

/* ==========================================================================
 * IP Protocol Numbers
 * ========================================================================== */

#define IPPROTO_ICMP    1   /**< Internet Control Message Protocol */
#define IPPROTO_TCP     6   /**< Transmission Control Protocol */
#define IPPROTO_UDP     17  /**< User Datagram Protocol */

/** IPv4 header */
typedef struct {
    uint8_t     version_ihl;    /**< Version (4 bits) + IHL (4 bits) */
    uint8_t     dscp_ecn;       /**< DSCP + ECN */
    uint16_t    total_length;   /**< Total length (header + data) */
    uint16_t    ident;          /**< Identification */
    uint16_t    flags_frag;     /**< Flags + fragment offset */
    uint8_t     ttl;            /**< Time to Live */
    uint8_t     protocol;       /**< Protocol (IPPROTO_*) */
    uint16_t    checksum;       /**< Header checksum */
    ipv4_addr_t src;            /**< Source IP */
    ipv4_addr_t dst;            /**< Destination IP */
} PACKED ipv4_header_t;

/** Extract IPv4 version from version_ihl */
#define IPV4_VERSION(h)  (((h)->version_ihl >> 4) & 0xF)
/** Extract IPv4 header length (in 32-bit words) */
#define IPV4_IHL(h)      ((h)->version_ihl & 0xF)
/** IPv4 header length in bytes */
#define IPV4_HDR_LEN(h)  (IPV4_IHL(h) * 4)

/* ==========================================================================
 * UDP Header
 * ========================================================================== */

typedef struct {
    uint16_t    src_port;   /**< Source port */
    uint16_t    dst_port;   /**< Destination port */
    uint16_t    length;     /**< UDP length (header + data) */
    uint16_t    checksum;   /**< Checksum (optional for IPv4) */
} PACKED udp_header_t;

/* ==========================================================================
 * TCP Header
 * ========================================================================== */

typedef struct {
    uint16_t    src_port;       /**< Source port */
    uint16_t    dst_port;       /**< Destination port */
    uint32_t    seq;            /**< Sequence number */
    uint32_t    ack;            /**< Acknowledgement number */
    uint8_t     data_offset;    /**< Data offset (header length in 32-bit words) */
    uint8_t     flags;          /**< TCP flags (SYN, ACK, FIN, etc.) */
    uint16_t    window;         /**< Receive window size */
    uint16_t    checksum;       /**< Checksum */
    uint16_t    urgent;         /**< Urgent pointer */
} PACKED tcp_header_t;

/** TCP flags */
#define TCP_FIN     (1 << 0)
#define TCP_SYN     (1 << 1)
#define TCP_RST     (1 << 2)
#define TCP_PSH     (1 << 3)
#define TCP_ACK     (1 << 4)
#define TCP_URG     (1 << 5)

/* ==========================================================================
 * Network Buffer (sk_buff equivalent)
 *
 * Represents a packet moving through the network stack.
 * Each layer adds/removes its own header.
 * ========================================================================== */

#define NET_BUF_HEADROOM    128     /**< Reserved space for headers */
#define NET_BUF_SIZE        1600    /**< Standard Ethernet MTU + headroom */

typedef struct net_buf {
    uint8_t         *data;          /**< Pointer to current start of data */
    uint8_t         *tail;          /**< Pointer to end of data */
    uint8_t         *head;          /**< Start of allocated buffer */
    uint8_t         *end;           /**< End of allocated buffer */
    uint32_t        len;            /**< Length of current data */
    struct net_buf  *next;          /**< Next buffer in chain */
} net_buf_t;

/* ==========================================================================
 * Network Interface (NIC abstraction)
 * ========================================================================== */

typedef struct net_device net_device_t;

/** NIC driver operations */
typedef struct {
    /** Initialize the hardware */
    status_t (*init)(net_device_t *dev);
    /** Send a packet */
    status_t (*send)(net_device_t *dev, net_buf_t *buf);
    /** Receive a packet (called from IRQ handler) */
    net_buf_t *(*recv)(net_device_t *dev);
    /** Get MAC address */
    void (*get_mac)(net_device_t *dev, mac_addr_t *mac);
    /** Enable/disable promiscuous mode */
    void (*set_promisc)(net_device_t *dev, bool enable);
} net_ops_t;

/** Network device */
struct net_device {
    char            name[16];       /**< Interface name (e.g. "eth0") */
    mac_addr_t      mac;            /**< Hardware MAC address */
    ipv4_addr_t     ip;             /**< Assigned IPv4 address */
    ipv4_addr_t     netmask;        /**< Subnet mask */
    ipv4_addr_t     gateway;        /**< Default gateway */
    uint32_t        mtu;            /**< Maximum Transmission Unit */
    bool            up;             /**< Interface is up */
    net_ops_t       *ops;           /**< Driver operations */
    void            *driver_data;   /**< Driver-private data */
    net_device_t    *next;          /**< Next device in global list */
};

/* ==========================================================================
 * Socket Abstraction (Stage 9)
 * ========================================================================== */

typedef enum {
    SOCK_STREAM = 1,    /**< TCP */
    SOCK_DGRAM  = 2,    /**< UDP */
    SOCK_RAW    = 3,    /**< Raw IP */
} sock_type_t;

typedef enum {
    AF_INET  = 2,       /**< IPv4 */
    AF_INET6 = 10,      /**< IPv6 */
} addr_family_t;

typedef struct {
    addr_family_t   family;
    uint16_t        port;       /**< Network byte order */
    ipv4_addr_t     addr;       /**< Network byte order */
} sockaddr_in_t;

/* ==========================================================================
 * Public API — Stubs (Stage 9 Implementation)
 * ========================================================================== */

/**
 * @brief Initialize the network subsystem
 *
 * Sets up the global device list, ARP cache, routing table.
 * Called by kernel_init() when networking is enabled.
 */
void net_init(void);

/**
 * @brief Register a NIC driver
 *
 * @param dev  Initialized net_device_t structure
 * @return     STATUS_OK on success
 */
status_t net_register_device(net_device_t *dev);

/**
 * @brief Receive and dispatch an incoming packet
 *
 * Called from the NIC interrupt handler. Dispatches to the
 * appropriate protocol handler based on EtherType.
 *
 * @param dev  Network device that received the packet
 * @param buf  Received packet buffer
 */
void net_receive(net_device_t *dev, net_buf_t *buf);

/**
 * @brief Allocate a network buffer
 *
 * @return  Initialized net_buf_t, or NULL on failure
 */
net_buf_t *net_buf_alloc(void);

/**
 * @brief Free a network buffer
 *
 * @param buf  Buffer to free
 */
void net_buf_free(net_buf_t *buf);

/**
 * @brief Compute the Internet checksum (RFC 1071)
 *
 * @param data   Data to checksum
 * @param len    Length in bytes
 * @return       One's complement 16-bit checksum
 */
uint16_t net_checksum(const void *data, size_t len);

/**
 * @brief Get a network device by name
 *
 * @param name  Interface name (e.g. "eth0")
 * @return      net_device_t*, or NULL if not found
 */
net_device_t *net_get_device(const char *name);

#endif /* NET_NET_H */
