/**
 * @file drivers/serial/serial.c
 * @brief UART 16550 serial port driver
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <drivers/serial.h>
#include <kernel/types.h>
#include <arch/x86_64/io.h>
#include <hal/cpu.h>

/**
 * @brief Initialize a UART port
 */
status_t serial_init(uint16_t base)
{
    /* Disable all interrupts during configuration */
    outb(base + UART_INT_EN, 0x00);

    /* Enable DLAB (Divisor Latch Access Bit) to set baud rate */
    outb(base + UART_LINE_CTRL, LCR_DLAB);

    /* Set baud rate divisor = 1 → 115200 baud
     * Divisor low byte first, then high byte */
    outb(base + UART_BAUD_LO, (uint8_t)(BAUD_115200 & 0xFF));
    outb(base + UART_BAUD_HI, (uint8_t)((BAUD_115200 >> 8) & 0xFF));

    /* Configure line: 8 data bits, no parity, 1 stop bit (8N1)
     * Clears DLAB at the same time */
    outb(base + UART_LINE_CTRL, LCR_WORD_LEN_8 | LCR_NO_PARITY | LCR_STOP_1);

    /* Enable and reset FIFO, trigger at 14 bytes */
    outb(base + UART_FIFO_CTRL, FCR_ENABLE | FCR_CLEAR_RX | FCR_CLEAR_TX
                                 | FCR_TRIGGER_14);

    /* Enable DTR, RTS, and AUX_OUT2 (needed to enable IRQs through PIC) */
    outb(base + UART_MODEM_CTRL, MCR_DTR | MCR_RTS | MCR_AUX_OUT2);

    /* === Self-test via loopback ===
     * Set loopback mode, send 0xAE, check we get 0xAE back */
    outb(base + UART_MODEM_CTRL, MCR_LOOPBACK | MCR_AUX_OUT2);

    /* Send test byte */
    outb(base + UART_DATA, 0xAE);

    /* Wait briefly for loopback data to arrive */
    uint32_t timeout = 100000;
    while (timeout-- > 0 && !(inb(base + UART_LINE_STAT) & LSR_DATA_READY))
        ;

    /* If we didn't get the test byte back, the port is faulty */
    if (!(inb(base + UART_LINE_STAT) & LSR_DATA_READY)) {
        return STATUS_ERROR;
    }
    if (inb(base + UART_DATA) != 0xAE) {
        return STATUS_ERROR;
    }

    /* Restore normal (non-loopback) operation */
    outb(base + UART_MODEM_CTRL, MCR_DTR | MCR_RTS | MCR_AUX_OUT2);

    return STATUS_OK;
}

/**
 * @brief Wait until the transmit buffer is empty, then send one byte
 */
void serial_putc(uint16_t base, char byte)
{
    /* Spin until the transmit holding register is empty */
    uint32_t attempts = 100000;
    while (!(inb(base + UART_LINE_STAT) & LSR_TX_EMPTY)) {
        if (--attempts == 0) { return; } /* Diagnostics must not hang on absent UART. */
        cpu_pause();
    }

    outb(base + UART_DATA, (uint8_t)byte);
}

/**
 * @brief Write a null-terminated string to the serial port
 *
 * Converts bare '\n' to '\r\n' for proper terminal line ending.
 */
void serial_puts(uint16_t base, const char *str)
{
    for (size_t i = 0; str[i] != '\0'; i++) {
        if (str[i] == '\n') {
            serial_putc(base, '\r');
        }
        serial_putc(base, str[i]);
    }
}

/**
 * @brief Write N raw bytes to the serial port
 */
void serial_write(uint16_t base, const char *buf, size_t len)
{
    for (size_t i = 0; i < len; i++) {
        serial_putc(base, buf[i]);
    }
}

/**
 * @brief Check if a byte is waiting in the receive buffer
 */
bool serial_data_ready(uint16_t base)
{
    return (inb(base + UART_LINE_STAT) & LSR_DATA_READY) != 0;
}

/**
 * @brief Blocking read of one byte from the serial port
 */
char serial_getc(uint16_t base)
{
    while (!serial_data_ready(base))
        cpu_pause();

    return (char)inb(base + UART_DATA);
}
