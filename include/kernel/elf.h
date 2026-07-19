/**
 * @file include/kernel/elf.h
 * @brief ELF64 executable loader interface
 *
 * The ELF (Executable and Linkable Format) loader reads ELF64 binaries,
 * validates their headers, maps their segments into a process address space,
 * and returns the entry point address.
 *
 * ELF64 structure:
 *   ELF Header       (64 bytes) — magic, type, arch, entry point, offsets
 *   Program Headers  (n × 56 bytes) — loadable segments (LOAD, DYNAMIC, etc.)
 *   Section Headers  (n × 64 bytes) — debug info, symbol table (not needed for exec)
 *
 * Loading process:
 *   1. Read and validate ELF header (magic, class=64, arch=x86_64, type=ET_EXEC)
 *   2. Walk program headers — for each PT_LOAD segment:
 *      a. Allocate physical frames for p_memsz bytes
 *      b. Map virtual address p_vaddr → physical frames in process address space
 *      c. Copy p_filesz bytes from file offset p_offset
 *      d. Zero remaining bytes [p_filesz, p_memsz) (BSS)
 *   3. Return e_entry (virtual entry point address)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef KERNEL_ELF_H
#define KERNEL_ELF_H

#include <kernel/types.h>
#include <mm/vmm.h>

/* ==========================================================================
 * ELF64 Header Constants
 * ========================================================================== */

/** ELF magic number — first 4 bytes of every ELF file */
#define ELF_MAGIC0  0x7F
#define ELF_MAGIC1  'E'
#define ELF_MAGIC2  'L'
#define ELF_MAGIC3  'F'

/** ELF class (EI_CLASS) */
#define ELFCLASS32  1   /**< 32-bit ELF */
#define ELFCLASS64  2   /**< 64-bit ELF */

/** ELF data encoding (EI_DATA) */
#define ELFDATA2LSB 1   /**< Little-endian */
#define ELFDATA2MSB 2   /**< Big-endian */

/** ELF file type (e_type) */
#define ET_NONE     0   /**< No type */
#define ET_REL      1   /**< Relocatable */
#define ET_EXEC     2   /**< Executable */
#define ET_DYN      3   /**< Shared object */
#define ET_CORE     4   /**< Core dump */

/** ELF machine type (e_machine) */
#define EM_NONE     0   /**< No machine */
#define EM_386      3   /**< Intel 80386 */
#define EM_X86_64   62  /**< AMD x86-64 */

/** ELF version */
#define EV_CURRENT  1

/* ==========================================================================
 * ELF64 Program Header (Segment) Types
 * ========================================================================== */

#define PT_NULL     0           /**< Unused entry */
#define PT_LOAD     1           /**< Loadable segment */
#define PT_DYNAMIC  2           /**< Dynamic linking info */
#define PT_INTERP   3           /**< Program interpreter path */
#define PT_NOTE     4           /**< Auxiliary info */
#define PT_PHDR     6           /**< Program header table itself */
#define PT_TLS      7           /**< Thread-local storage */
#define PT_GNU_STACK 0x6474E551 /**< GNU stack permissions */

/* ==========================================================================
 * ELF64 Segment Flags
 * ========================================================================== */

#define PF_X    (1 << 0)   /**< Execute */
#define PF_W    (1 << 1)   /**< Write */
#define PF_R    (1 << 2)   /**< Read */

/* ==========================================================================
 * ELF64 Data Structures
 * ========================================================================== */

/** ELF identification array indices */
#define EI_MAG0     0   /**< Magic byte 0 */
#define EI_MAG1     1   /**< Magic byte 1 */
#define EI_MAG2     2   /**< Magic byte 2 */
#define EI_MAG3     3   /**< Magic byte 3 */
#define EI_CLASS    4   /**< File class */
#define EI_DATA     5   /**< Data encoding */
#define EI_VERSION  6   /**< ELF version */
#define EI_OSABI    7   /**< OS/ABI identification */
#define EI_NIDENT   16  /**< Size of e_ident array */

/** ELF64 file header (64 bytes) */
typedef struct {
    uint8_t  e_ident[EI_NIDENT]; /**< Magic number and other info */
    uint16_t e_type;              /**< Object file type (ET_*) */
    uint16_t e_machine;           /**< Architecture (EM_*) */
    uint32_t e_version;           /**< ELF version (EV_CURRENT) */
    uint64_t e_entry;             /**< Virtual entry point address */
    uint64_t e_phoff;             /**< Program header table file offset */
    uint64_t e_shoff;             /**< Section header table file offset */
    uint32_t e_flags;             /**< Processor-specific flags */
    uint16_t e_ehsize;            /**< ELF header size (64 bytes) */
    uint16_t e_phentsize;         /**< Program header entry size (56 bytes) */
    uint16_t e_phnum;             /**< Number of program header entries */
    uint16_t e_shentsize;         /**< Section header entry size */
    uint16_t e_shnum;             /**< Number of section header entries */
    uint16_t e_shstrndx;          /**< Section name string table index */
} PACKED elf64_ehdr_t;

/** ELF64 program header / segment descriptor (56 bytes) */
typedef struct {
    uint32_t p_type;    /**< Segment type (PT_*) */
    uint32_t p_flags;   /**< Segment flags (PF_*) */
    uint64_t p_offset;  /**< Segment file offset */
    uint64_t p_vaddr;   /**< Segment virtual address */
    uint64_t p_paddr;   /**< Segment physical address (usually same as vaddr) */
    uint64_t p_filesz;  /**< Segment size in file */
    uint64_t p_memsz;   /**< Segment size in memory (>= p_filesz; diff = BSS) */
    uint64_t p_align;   /**< Segment alignment (power of 2) */
} PACKED elf64_phdr_t;

/* ==========================================================================
 * ELF Load Result
 * ========================================================================== */

typedef struct {
    uint64_t    entry;          /**< Virtual entry point (e_entry) */
    uint64_t    load_base;      /**< Lowest virtual address loaded */
    uint64_t    load_end;       /**< Highest virtual address loaded (exclusive) */
    uint64_t    phdr_vaddr;     /**< Virtual address of program headers (for auxv) */
    uint16_t    phdr_count;     /**< Number of program headers (for auxv) */
    uint16_t    phdr_size;      /**< Size of each program header entry */
} elf_load_result_t;

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Validate an ELF64 header
 *
 * Checks magic number, class (64-bit), data encoding (little-endian),
 * machine type (x86_64), and file type (ET_EXEC or ET_DYN).
 *
 * @param ehdr  Pointer to the ELF64 header
 * @return      STATUS_OK if valid, STATUS_INVALID if not a valid x86_64 ELF
 */
status_t elf_validate(const elf64_ehdr_t *ehdr);

/**
 * @brief Load an ELF64 binary into a process address space
 *
 * Maps all PT_LOAD segments from the binary data into the given
 * vmm_space_t. Sets up page table entries with appropriate permissions
 * (read, write, execute as indicated by segment flags).
 *
 * The binary data must be accessible at `data` (e.g. from initramfs or disk).
 *
 * @param data    Pointer to ELF64 binary data in memory
 * @param size    Size of the binary data in bytes
 * @param space   Virtual address space to load into
 * @param result  Output: load addresses and entry point
 * @return        STATUS_OK on success, error code on failure
 */
status_t elf_load(const void *data, size_t size,
                   vmm_space_t *space, elf_load_result_t *result);

/**
 * @brief Get the ELF64 header from binary data
 *
 * @param data   Pointer to binary data
 * @param size   Size of data
 * @return       Pointer to elf64_ehdr_t, or NULL if data too small
 */
const elf64_ehdr_t *elf_get_header(const void *data, size_t size);

/**
 * @brief Translate ELF segment flags (PF_*) to VMM page flags (PTE_*)
 *
 * @param elf_flags  ELF segment flags (PF_R | PF_W | PF_X)
 * @return           VMM page table entry flags (PTE_PRESENT | PTE_USER | ...)
 */
uint64_t elf_flags_to_pte(uint32_t elf_flags);

#endif /* KERNEL_ELF_H */
