/**
 * @file include/fs/vfs.h
 * @brief Virtual Filesystem Switch (VFS) abstraction layer
 *
 * The VFS provides a uniform interface over any underlying filesystem.
 * Concrete filesystems (ext2, FAT32, tmpfs, devfs) register themselves
 * with the VFS and mount at specific paths.
 *
 * Architecture:
 *
 *   vfs_open("/etc/passwd")
 *         │
 *         ▼
 *   Path resolution → mount point lookup → delegate to fs_ops->open()
 *         │
 *         ▼
 *   Returns vfs_file_t* (file descriptor object)
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#ifndef FS_VFS_H
#define FS_VFS_H

#include <kernel/types.h>

/* ==========================================================================
 * Limits
 * ========================================================================== */

#define VFS_MAX_PATH        256     /**< Maximum path length */
#define VFS_MAX_NAME        64      /**< Maximum filename length */
#define VFS_MAX_MOUNTS      16      /**< Maximum simultaneous mount points */
#define VFS_MAX_OPEN_FILES  256     /**< Maximum open file descriptors */

/* ==========================================================================
 * File Types
 * ========================================================================== */

typedef enum {
    VFS_TYPE_UNKNOWN    = 0,
    VFS_TYPE_FILE       = 1,    /**< Regular file */
    VFS_TYPE_DIR        = 2,    /**< Directory */
    VFS_TYPE_SYMLINK    = 3,    /**< Symbolic link */
    VFS_TYPE_CHARDEV    = 4,    /**< Character device */
    VFS_TYPE_BLOCKDEV   = 5,    /**< Block device */
    VFS_TYPE_PIPE       = 6,    /**< Pipe / FIFO */
    VFS_TYPE_SOCKET     = 7,    /**< Socket */
} vfs_type_t;

/* ==========================================================================
 * File Open Flags
 * ========================================================================== */

#define VFS_O_READ      (1 << 0)    /**< Open for reading */
#define VFS_O_WRITE     (1 << 1)    /**< Open for writing */
#define VFS_O_APPEND    (1 << 2)    /**< Append mode */
#define VFS_O_CREATE    (1 << 3)    /**< Create if not exists */
#define VFS_O_TRUNC     (1 << 4)    /**< Truncate on open */
#define VFS_O_EXCL      (1 << 5)    /**< Fail if exists (with O_CREATE) */
#define VFS_O_NONBLOCK  (1 << 6)    /**< Non-blocking I/O */
#define VFS_O_RDWR      (VFS_O_READ | VFS_O_WRITE)

/* ==========================================================================
 * File Stat Structure
 * ========================================================================== */

typedef struct {
    uint64_t    inode;      /**< Inode number */
    vfs_type_t  type;       /**< File type */
    uint32_t    mode;       /**< Permission bits */
    uint64_t    size;       /**< File size in bytes */
    uint64_t    blocks;     /**< Number of blocks allocated */
    uint32_t    uid;        /**< Owner user ID */
    uint32_t    gid;        /**< Owner group ID */
    uint64_t    atime;      /**< Last access time (unix timestamp) */
    uint64_t    mtime;      /**< Last modification time */
    uint64_t    ctime;      /**< Last status change time */
} vfs_stat_t;

/* ==========================================================================
 * Directory Entry
 * ========================================================================== */

typedef struct {
    uint64_t    inode;              /**< Inode number of this entry */
    vfs_type_t  type;               /**< File type */
    char        name[VFS_MAX_NAME]; /**< Filename (null-terminated) */
} vfs_dirent_t;

/* ==========================================================================
 * Forward declarations
 * ========================================================================== */

typedef struct vfs_node    vfs_node_t;
typedef struct vfs_fs      vfs_fs_t;
typedef struct vfs_file    vfs_file_t;
typedef struct vfs_mount   vfs_mount_t;

/* ==========================================================================
 * Filesystem Operations Table (function pointer vtable)
 *
 * Every filesystem driver must implement these operations.
 * NULL pointers indicate the operation is not supported.
 * ========================================================================== */

typedef struct {
    /** Open a file, return a file handle or NULL */
    vfs_file_t *(*open)(vfs_node_t *node, uint32_t flags);

    /** Close a file handle */
    status_t    (*close)(vfs_file_t *file);

    /** Read bytes from file */
    ssize_t     (*read)(vfs_file_t *file, void *buf, size_t len);

    /** Write bytes to file */
    ssize_t     (*write)(vfs_file_t *file, const void *buf, size_t len);

    /** Seek within file */
    status_t    (*seek)(vfs_file_t *file, int64_t offset, int whence);

    /** Get file statistics */
    status_t    (*stat)(vfs_node_t *node, vfs_stat_t *stat);

    /** Read directory entry (index-based) */
    status_t    (*readdir)(vfs_node_t *dir, uint64_t index, vfs_dirent_t *out);

    /** Look up a name within a directory */
    vfs_node_t *(*lookup)(vfs_node_t *dir, const char *name);

    /** Create a new file */
    status_t    (*create)(vfs_node_t *dir, const char *name, uint32_t mode);

    /** Remove a file */
    status_t    (*unlink)(vfs_node_t *dir, const char *name);

    /** Create a directory */
    status_t    (*mkdir)(vfs_node_t *dir, const char *name, uint32_t mode);

    /** Remove a directory */
    status_t    (*rmdir)(vfs_node_t *dir, const char *name);

    /** Truncate file to given size */
    status_t    (*truncate)(vfs_node_t *node, uint64_t size);

    /** Synchronize filesystem to disk */
    status_t    (*sync)(vfs_fs_t *fs);
} vfs_ops_t;

/* ==========================================================================
 * VFS Node (inode abstraction)
 *
 * A vfs_node_t represents a single file, directory, or device in the VFS.
 * It is the central object in the VFS — every path resolves to a node.
 * ========================================================================== */

struct vfs_node {
    char        name[VFS_MAX_NAME]; /**< Filename component */
    uint64_t    inode;              /**< Inode number (filesystem-local) */
    vfs_type_t  type;               /**< File type */
    uint32_t    mode;               /**< Permissions */
    uint64_t    size;               /**< Size in bytes */
    uint32_t    uid;                /**< Owner UID */
    uint32_t    gid;                /**< Owner GID */
    uint32_t    ref_count;          /**< Reference count */
    vfs_ops_t  *ops;                /**< Filesystem operations for this node */
    vfs_fs_t   *fs;                 /**< Filesystem this node belongs to */
    void       *fs_data;            /**< Filesystem-private data */
};

/* ==========================================================================
 * Filesystem Instance
 * ========================================================================== */

struct vfs_fs {
    const char  *name;          /**< Filesystem type name (e.g. "tmpfs") */
    vfs_node_t  *root;          /**< Root node of this filesystem */
    vfs_ops_t   *ops;           /**< Filesystem operations */
    void        *fs_data;       /**< Filesystem-private data */
};

/* ==========================================================================
 * Open File Handle
 * ========================================================================== */

#define VFS_SEEK_SET    0   /**< Seek from beginning */
#define VFS_SEEK_CUR    1   /**< Seek from current position */
#define VFS_SEEK_END    2   /**< Seek from end */

struct vfs_file {
    vfs_node_t  *node;      /**< Underlying VFS node */
    uint64_t     offset;    /**< Current read/write position */
    uint32_t     flags;     /**< Open flags (VFS_O_*) */
    uint32_t     ref_count; /**< Reference count */
};

/* ==========================================================================
 * Mount Point
 * ========================================================================== */

struct vfs_mount {
    char        path[VFS_MAX_PATH]; /**< Mount point path */
    vfs_fs_t   *fs;                 /**< Mounted filesystem */
    bool        active;             /**< Is this slot in use? */
};

/* ==========================================================================
 * Public API
 * ========================================================================== */

/**
 * @brief Initialize the VFS subsystem
 *
 * Sets up internal state. Must be called before any other VFS function.
 */
void vfs_init(void);

/**
 * @brief Mount a filesystem at the given path
 *
 * @param path  Mount point path (e.g. "/", "/dev", "/proc")
 * @param fs    Filesystem to mount
 * @return      STATUS_OK on success
 */
status_t vfs_mount(const char *path, vfs_fs_t *fs);

/**
 * @brief Unmount a filesystem
 *
 * @param path  Mount point path
 * @return      STATUS_OK on success
 */
status_t vfs_unmount(const char *path);

/**
 * @brief Resolve an absolute path to a VFS node
 *
 * @param path  Absolute path (e.g. "/etc/passwd")
 * @return      Pointer to vfs_node_t, or NULL if not found
 */
vfs_node_t *vfs_resolve(const char *path);

/**
 * @brief Open a file by path
 *
 * @param path   Absolute path
 * @param flags  Open flags (VFS_O_*)
 * @return       Open file handle, or NULL on failure
 */
vfs_file_t *vfs_open(const char *path, uint32_t flags);

/**
 * @brief Close an open file handle
 *
 * @param file  File handle to close
 * @return      STATUS_OK
 */
status_t vfs_close(vfs_file_t *file);

/**
 * @brief Read from an open file
 *
 * @param file  Open file handle
 * @param buf   Buffer to read into
 * @param len   Number of bytes to read
 * @return      Bytes actually read, or negative error code
 */
ssize_t vfs_read(vfs_file_t *file, void *buf, size_t len);

/**
 * @brief Write to an open file
 *
 * @param file  Open file handle
 * @param buf   Buffer to write from
 * @param len   Number of bytes to write
 * @return      Bytes actually written, or negative error code
 */
ssize_t vfs_write(vfs_file_t *file, const void *buf, size_t len);

/**
 * @brief Seek within an open file
 *
 * @param file    Open file handle
 * @param offset  Seek offset
 * @param whence  VFS_SEEK_SET / VFS_SEEK_CUR / VFS_SEEK_END
 * @return        STATUS_OK on success
 */
status_t vfs_seek(vfs_file_t *file, int64_t offset, int whence);

/**
 * @brief Get file statistics for a path
 *
 * @param path  Path to stat
 * @param stat  Output stat structure
 * @return      STATUS_OK on success
 */
status_t vfs_stat(const char *path, vfs_stat_t *stat);

/**
 * @brief Read a directory entry
 *
 * @param path   Path to directory
 * @param index  Entry index (0-based)
 * @param out    Output directory entry
 * @return       STATUS_OK if entry found, STATUS_NOT_FOUND if end of dir
 */
status_t vfs_readdir(const char *path, uint64_t index, vfs_dirent_t *out);

#endif /* FS_VFS_H */
