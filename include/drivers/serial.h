/**
 * @file include/drivers/serial.h
 * @brief Serial port (UART 16550) driver interface
 *
 * The serial port (COM1 at I/O base 0x3F8) serves two critical roles:
 *   1. Early kernel logging output (before VGA/framebuffer is initialized)
 *   2. Debugging channel when running under QEMU (-serial stdio)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef DRIVERS_SERIAL_H
#define DRIVERS_SERIAL_H

#include <kernel/types.h>

/* ==========================================================================
 * COM Port I/O Base Addresses
 * ========================================================================== */

#define COM1_BASE   0x3F8   /**< COM1 I/O base address */
#define COM2_BASE   0x2F8   /**< COM2 I/O base address */
#define COM3_BASE   0x3E8   /**< COM3 I/O base address */
#define COM4_BASE   0x2E8   /**< COM4 I/O base address */

/* ==========================================================================
 * UART Register Offsets (relative to port base)
 * ========================================================================== */

#define UART_DATA       0   /**< Data register (read=RX, write=TX) */
#define UART_INT_EN     1   /**< Interrupt enable register */
#define UART_FIFO_CTRL  2   /**< FIFO control register (write-only) */
#define UART_LINE_CTRL  3   /**< Line control register */
#define UART_MODEM_CTRL 4   /**< Modem control register */
#define UART_LINE_STAT  5   /**< Line status register (read-only) */
#define UART_MODEM_STAT 6   /**< Modem status register */
#define UART_SCRATCH    7   /**< Scratch register */

/* When DLAB=1 (bit 7 of LCR), offsets 0 and 1 become: */
#define UART_BAUD_LO    0   /**< Baud rate divisor LSB (DLAB=1) */
#define UART_BAUD_HI    1   /**< Baud rate divisor MSB (DLAB=1) */

/* ==========================================================================
 * UART Register Bit Definitions
 * ========================================================================== */

/* Line Control Register (LCR) */
#define LCR_WORD_LEN_5  0x00    /**< 5-bit words */
#define LCR_WORD_LEN_6  0x01    /**< 6-bit words */
#define LCR_WORD_LEN_7  0x02    /**< 7-bit words */
#define LCR_WORD_LEN_8  0x03    /**< 8-bit words (standard) */
#define LCR_STOP_1      0x00    /**< 1 stop bit */
#define LCR_STOP_2      0x04    /**< 2 stop bits */
#define LCR_NO_PARITY   0x00    /**< No parity */
#define LCR_ODD_PARITY  0x08    /**< Odd parity */
#define LCR_EVEN_PARITY 0x18    /**< Even parity */
#define LCR_DLAB        0x80    /**< Divisor Latch Access Bit */

/* Line Status Register (LSR) */
#define LSR_DATA_READY  0x01    /**< Data available in receive buffer */
#define LSR_TX_EMPTY    0x20    /**< Transmit buffer empty (ready to send) */
#define LSR_TX_IDLE     0x40    /**< Transmitter idle */

/* FIFO Control Register (FCR) */
#define FCR_ENABLE      0x01    /**< Enable FIFO */
#define FCR_CLEAR_RX    0x02    /**< Clear receive FIFO */
#define FCR_CLEAR_TX    0x04    /**< Clear transmit FIFO */
#define FCR_TRIGGER_1   0x00    /**< Interrupt trigger at 1 byte */
#define FCR_TRIGGER_4   0x40    /**< Interrupt trigger at 4 bytes */
#define FCR_TRIGGER_8   0x80    /**< Interrupt trigger at 8 bytes */
#define FCR_TRIGGER_14  0xC0    /**< Interrupt trigger at 14 bytes */

/* Modem Control Register (MCR) */
#define MCR_DTR         0x01    /**< Data Terminal Ready */
#define MCR_RTS         0x02    /**< Request to Send */
#define MCR_AUX_OUT2    0x08    /**< Auxiliary output 2 (enables IRQ) */
#define MCR_LOOPBACK    0x10    /**< Loopback mode (for self-test) */

/* Standard baud rate divisors (base clock = 115200) */
#define BAUD_115200     1       /**< Divisor for 115200 baud */
#define BAUD_57600      2
#define BAUD_38400      3
#define BAUD_9600       12
#define BAUD_2400       48

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize a serial port
 *
 * Configures the UART for 8N1 (8 data bits, no parity, 1 stop bit)
 * at 115200 baud with FIFO enabled. Tests the port with a loopback test.
 *
 * @param base   I/O base address of the COM port (e.g. COM1_BASE)
 * @return       STATUS_OK if port detected and initialized, STATUS_ERROR otherwise
 */
status_t serial_init(uint16_t base);

/**
 * @brief Write a single byte to the serial port
 *
 * Spins until the transmit buffer is empty, then sends the byte.
 *
 * @param base   I/O base address of the COM port
 * @param byte   Byte to transmit
 */
void serial_putc(uint16_t base, char byte);

/**
 * @brief Write a null-terminated string to the serial port
 *
 * @param base  I/O base address
 * @param str   String to transmit
 */
void serial_puts(uint16_t base, const char *str);

/**
 * @brief Write N bytes to the serial port
 *
 * @param base   I/O base address
 * @param buf    Buffer to transmit
 * @param len    Number of bytes
 */
void serial_write(uint16_t base, const char *buf, size_t len);

/**
 * @brief Check if a byte is available to read
 *
 * @param base  I/O base address
 * @return      true if data is ready
 */
bool serial_data_ready(uint16_t base);

/**
 * @brief Read a single byte from the serial port (blocking)
 *
 * Spins until data is available, then returns the byte.
 *
 * @param base  I/O base address
 * @return      Received byte
 */
char serial_getc(uint16_t base);

#endif /* DRIVERS_SERIAL_H */
