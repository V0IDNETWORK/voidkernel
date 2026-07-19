/**
 * @file fs/vfs.c
 * @brief Virtual Filesystem Switch implementation
 *
 * @author V0IDNETWORK <ilianothingg@gmail.com>
 * @license MIT
 */

#include <fs/vfs.h>
#include <lib/string.h>
#include <kernel/types.h>

/* ==========================================================================
 * Internal State
 * ========================================================================== */

/** Mount point table */
static vfs_mount_t mounts[VFS_MAX_MOUNTS];

/** Number of active mount points */
static uint32_t mount_count = 0;

/* ==========================================================================
 * Internal Helpers
 * ========================================================================== */

/**
 * @brief Find the most-specific mount point for a given path
 *
 * For path "/etc/passwd", if we have mounts at "/" and "/etc",
 * this returns the "/etc" mount.
 *
 * @param path  Absolute path
 * @return      Best-match mount, or NULL if no mounts
 */
static vfs_mount_t *find_mount(const char *path)
{
    vfs_mount_t *best  = NULL;
    size_t       blen  = 0;

    for (uint32_t i = 0; i < VFS_MAX_MOUNTS; i++) {
        if (!mounts[i].active) continue;

        size_t mlen = strlen(mounts[i].path);

        /* Check if mount path is a prefix of the requested path */
        if (strncmp(path, mounts[i].path, mlen) == 0) {
            /* Path must end at a directory boundary */
            if (path[mlen] == '/' || path[mlen] == '\0' || mlen == 1) {
                if (mlen > blen) {
                    best = &mounts[i];
                    blen = mlen;
                }
            }
        }
    }

    return best;
}

/**
 * @brief Strip the mount point prefix from a path
 *
 * Given path "/etc/passwd" and mount "/etc", returns "/passwd".
 * Given path "/" and mount "/", returns "/".
 *
 * @param path    Full absolute path
 * @param mpath   Mount point path
 * @return        Pointer within path after the mount prefix
 */
static const char *strip_mount_prefix(const char *path, const char *mpath)
{
    size_t mlen = strlen(mpath);

    /* Skip over the mount prefix */
    const char *rel = path + mlen;

    /* Ensure we start with '/' or at end of string */
    if (*rel == '\0') return "/";
    if (*rel == '/') return rel;

    return path;   /* Fallback */
}

/**
 * @brief Walk a path component by component starting from a root node
 *
 * @param root       Starting node (root of the mounted filesystem)
 * @param rel_path   Path relative to root (must start with '/')
 * @return           Final node, or NULL if any component not found
 */
static vfs_node_t *path_walk(vfs_node_t *root, const char *rel_path)
{
    if (!root || !rel_path) return NULL;

    /* Skip leading slash */
    const char *p = rel_path;
    while (*p == '/') p++;

    /* Root itself */
    if (*p == '\0') return root;

    vfs_node_t *current = root;

    char component[VFS_MAX_NAME];

    while (*p != '\0') {
        /* Extract next path component */
        size_t i = 0;
        while (*p != '\0' && *p != '/' && i < VFS_MAX_NAME - 1) {
            component[i++] = *p++;
        }
        component[i] = '\0';

        /* Skip consecutive slashes */
        while (*p == '/') p++;

        /* Handle "." (current directory) */
        if (strcmp(component, ".") == 0) {
            continue;
        }

        /* Handle ".." (parent directory — not yet supported, return NULL) */
        if (strcmp(component, "..") == 0) {
            /* TODO: implement parent traversal */
            return NULL;
        }

        /* Look up the component in the current directory */
        if (!current->ops || !current->ops->lookup) return NULL;

        vfs_node_t *next = current->ops->lookup(current, component);
        if (!next) return NULL;

        current = next;
    }

    return current;
}

/* ==========================================================================
 * Public API
 * ========================================================================== */

void vfs_init(void)
{
    memset(mounts, 0, sizeof(mounts));
    mount_count = 0;
}

status_t vfs_mount(const char *path, vfs_fs_t *fs)
{
    if (!path || !fs || !fs->root) return STATUS_INVALID;

    /* Check for duplicate mount */
    for (uint32_t i = 0; i < VFS_MAX_MOUNTS; i++) {
        if (mounts[i].active && strcmp(mounts[i].path, path) == 0) {
            return STATUS_EXISTS;
        }
    }

    /* Find a free mount slot */
    for (uint32_t i = 0; i < VFS_MAX_MOUNTS; i++) {
        if (!mounts[i].active) {
            strncpy(mounts[i].path, path, VFS_MAX_PATH - 1);
            mounts[i].path[VFS_MAX_PATH - 1] = '\0';
            mounts[i].fs     = fs;
            mounts[i].active = true;
            mount_count++;
            return STATUS_OK;
        }
    }

    return STATUS_NO_MEMORY;
}

status_t vfs_unmount(const char *path)
{
    for (uint32_t i = 0; i < VFS_MAX_MOUNTS; i++) {
        if (mounts[i].active && strcmp(mounts[i].path, path) == 0) {
            if (mounts[i].fs->ops && mounts[i].fs->ops->sync) {
                mounts[i].fs->ops->sync(mounts[i].fs);
            }
            mounts[i].active = false;
            mount_count--;
            return STATUS_OK;
        }
    }
    return STATUS_NOT_FOUND;
}

vfs_node_t *vfs_resolve(const char *path)
{
    if (!path || path[0] != '/') return NULL;

    vfs_mount_t *mount = find_mount(path);
    if (!mount || !mount->fs || !mount->fs->root) return NULL;

    const char *rel = strip_mount_prefix(path, mount->path);
    return path_walk(mount->fs->root, rel);
}

vfs_file_t *vfs_open(const char *path, uint32_t flags)
{
    vfs_node_t *node = vfs_resolve(path);
    if (!node) return NULL;

    if (!node->ops || !node->ops->open) return NULL;

    vfs_file_t *file = node->ops->open(node, flags);
    return file;
}

status_t vfs_close(vfs_file_t *file)
{
    if (!file) return STATUS_INVALID;
    if (!file->node || !file->node->ops || !file->node->ops->close) {
        return STATUS_NOT_IMPL;
    }
    return file->node->ops->close(file);
}

ssize_t vfs_read(vfs_file_t *file, void *buf, size_t len)
{
    if (!file || !buf) return STATUS_INVALID;
    if (!(file->flags & VFS_O_READ)) return STATUS_PERM;
    if (!file->node->ops || !file->node->ops->read) return STATUS_NOT_IMPL;

    ssize_t n = file->node->ops->read(file, buf, len);
    if (n > 0) file->offset += (uint64_t)n;
    return n;
}

ssize_t vfs_write(vfs_file_t *file, const void *buf, size_t len)
{
    if (!file || !buf) return STATUS_INVALID;
    if (!(file->flags & VFS_O_WRITE)) return STATUS_PERM;
    if (!file->node->ops || !file->node->ops->write) return STATUS_NOT_IMPL;

    ssize_t n = file->node->ops->write(file, buf, len);
    if (n > 0) file->offset += (uint64_t)n;
    return n;
}

status_t vfs_seek(vfs_file_t *file, int64_t offset, int whence)
{
    if (!file) return STATUS_INVALID;
    if (!file->node->ops || !file->node->ops->seek) return STATUS_NOT_IMPL;
    return file->node->ops->seek(file, offset, whence);
}

status_t vfs_stat(const char *path, vfs_stat_t *stat)
{
    if (!stat) return STATUS_INVALID;

    vfs_node_t *node = vfs_resolve(path);
    if (!node) return STATUS_NOT_FOUND;

    if (!node->ops || !node->ops->stat) return STATUS_NOT_IMPL;
    return node->ops->stat(node, stat);
}

status_t vfs_readdir(const char *path, uint64_t index, vfs_dirent_t *out)
{
    if (!out) return STATUS_INVALID;

    vfs_node_t *node = vfs_resolve(path);
    if (!node) return STATUS_NOT_FOUND;

    if (node->type != VFS_TYPE_DIR) return STATUS_INVALID;
    if (!node->ops || !node->ops->readdir) return STATUS_NOT_IMPL;

    return node->ops->readdir(node, index, out);
}
