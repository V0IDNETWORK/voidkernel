/** @file Bounded in-memory filesystem. All contents are lost on power off. */
#ifndef FS_RAMFS_H
#define FS_RAMFS_H
#include <kernel/types.h>
#define RAMFS_NODES 64
#define RAMFS_NAME 40
#define RAMFS_MAX_FILE 65536U
typedef struct {
    bool used, directory;
    unsigned parent;
    char name[RAMFS_NAME];
    size_t size;
    uint8_t *data;
} ramfs_node_t;
void ramfs_init(void);
int ramfs_lookup(const char *path);
int ramfs_create(const char *path, bool directory);
const ramfs_node_t *ramfs_node(unsigned node);
status_t ramfs_write(unsigned node, size_t at, const void *data, size_t size);
status_t ramfs_truncate(unsigned node);
status_t ramfs_remove(const char *path);
status_t ramfs_move(const char *from, const char *to);
status_t ramfs_copy(const char *from, const char *to);
#endif
