/**
 * @file net/net.c
 * @brief Network subsystem stubs — full implementation in Stage 9
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <net/net.h>
#include <lib/string.h>
#include <lib/mem.h>
#include <kernel/types.h>

/* ==========================================================================
 * Global State
 * ========================================================================== */

static net_device_t *device_list = NULL;
static bool          net_ready   = false;

/* ==========================================================================
 * Public API Stubs
 * ========================================================================== */

void net_init(void)
{
    device_list = NULL;
    net_ready   = true;
    /* TODO Stage 9:
     * - Initialize ARP cache
     * - Initialize routing table
     * - Initialize socket layer
     * - Initialize TCP connection table
     */
}

status_t net_register_device(net_device_t *dev)
{
    if (!dev || !dev->ops) return STATUS_INVALID;

    /* Initialize the device */
    if (dev->ops->init) {
        status_t s = dev->ops->init(dev);
        if (s != STATUS_OK) return s;
    }

    /* Get MAC address */
    if (dev->ops->get_mac) {
        dev->ops->get_mac(dev, &dev->mac);
    }

    /* Add to device list */
    dev->next   = device_list;
    device_list = dev;

    dev->up = true;
    return STATUS_OK;
}

void net_receive(net_device_t *dev, net_buf_t *buf)
{
    if (!dev || !buf || !net_ready) {
        if (buf) net_buf_free(buf);
        return;
    }

    /* TODO Stage 9: Parse Ethernet header and dispatch to IPv4/ARP/IPv6 */
    (void)dev;
    net_buf_free(buf);
}

net_buf_t *net_buf_alloc(void)
{
    net_buf_t *buf = kmalloc(sizeof(net_buf_t) + NET_BUF_SIZE);
    if (!buf) return NULL;

    memset(buf, 0, sizeof(net_buf_t));
    buf->head = (uint8_t *)buf + sizeof(net_buf_t);
    buf->end  = buf->head + NET_BUF_SIZE;
    buf->data = buf->head + NET_BUF_HEADROOM;
    buf->tail = buf->data;
    buf->len  = 0;
    buf->next = NULL;
    return buf;
}

void net_buf_free(net_buf_t *buf)
{
    if (!buf) return;
    kfree(buf);
}

uint16_t net_checksum(const void *data, size_t len)
{
    const uint16_t *words = (const uint16_t *)data;
    uint32_t sum = 0;

    while (len > 1) {
        sum += *words++;
        len -= 2;
    }

    /* Handle odd byte */
    if (len == 1) {
        sum += *(const uint8_t *)words;
    }

    /* Fold 32-bit sum to 16 bits */
    while (sum >> 16) {
        sum = (sum & 0xFFFF) + (sum >> 16);
    }

    return (uint16_t)~sum;
}

net_device_t *net_get_device(const char *name)
{
    if (!name) return NULL;
    net_device_t *dev = device_list;
    while (dev) {
        if (strcmp(dev->name, name) == 0) return dev;
        dev = dev->next;
    }
    return NULL;
}
