#include <fs/ramfs.h>
#include <mm/heap.h>
#include <lib/string.h>
static ramfs_node_t nodes[RAMFS_NODES];
static int child(unsigned parent, const char *name)
{
    for (unsigned n = 1; n < RAMFS_NODES; ++n) {
        if (nodes[n].used && nodes[n].parent == parent && !strcmp(nodes[n].name, name)) { return (int)n; }
    }
    return STATUS_NOT_FOUND;
}
static int walk(const char *path, bool parent, char *last)
{
    if (!path || *path != '/' || strlen(path) > 255) { return STATUS_INVALID; }
    unsigned node = 0; ++path;
    while (*path) {
        while (*path == '/') { ++path; }
        if (!*path) { break; }
        char name[RAMFS_NAME]; size_t length = 0;
        while (*path && *path != '/') {
            if ((unsigned char)*path < 32 || length == RAMFS_NAME - 1) { return STATUS_INVALID; }
            name[length++] = *path++;
        }
        name[length] = 0;
        const char *tail = path; while (*tail == '/') { ++tail; }
        if (parent && !*tail) {
            if (!strcmp(name, ".") || !strcmp(name, "..")) { return STATUS_INVALID; }
            memcpy(last, name, length + 1); return (int)node;
        }
        if (!strcmp(name, ".")) { continue; }
        if (!strcmp(name, "..")) { node = nodes[node].parent; continue; }
        int next = child(node, name);
        if (next < 0) { return next; }
        if (*tail && !nodes[next].directory) { return STATUS_INVALID; }
        node = (unsigned)next;
    }
    return parent ? STATUS_INVALID : (int)node;
}
void ramfs_init(void)
{
    for (unsigned n = 0; n < RAMFS_NODES; ++n) { if (nodes[n].data) { heap_free(nodes[n].data); } }
    memset(nodes, 0, sizeof(nodes)); nodes[0].used = true; nodes[0].directory = true;
    nodes[0].name[0] = '/';
    (void)ramfs_create("/home", true); (void)ramfs_create("/bin", true);
    (void)ramfs_create("/system", true);
    int readme = ramfs_create("/home/readme.txt", false);
    const char *message = "VOIDKERNEL RAM filesystem. Files disappear when the guest stops.\n";
    if (readme >= 0) { (void)ramfs_write((unsigned)readme, 0, message, strlen(message)); }
}
int ramfs_lookup(const char *path) { return walk(path, false, NULL); }
const ramfs_node_t *ramfs_node(unsigned node)
{ return node < RAMFS_NODES && nodes[node].used ? &nodes[node] : NULL; }
int ramfs_create(const char *path, bool directory)
{
    char name[RAMFS_NAME]; int parent = walk(path, true, name);
    if (parent < 0 || !nodes[parent].directory) { return STATUS_INVALID; }
    if (child((unsigned)parent, name) >= 0) { return STATUS_EXISTS; }
    for (unsigned n = 1; n < RAMFS_NODES; ++n) {
        if (!nodes[n].used) {
            nodes[n] = (ramfs_node_t){.used = true, .directory = directory, .parent = (unsigned)parent};
            memcpy(nodes[n].name, name, strlen(name) + 1); return (int)n;
        }
    }
    return STATUS_NO_MEMORY;
}
status_t ramfs_write(unsigned node, size_t at, const void *data, size_t size)
{
    if (node >= RAMFS_NODES || !nodes[node].used || nodes[node].directory ||
        at > RAMFS_MAX_FILE || size > RAMFS_MAX_FILE - at || (!data && size)) { return STATUS_INVALID; }
    ramfs_node_t *f = &nodes[node];
    if (!size) { return STATUS_OK; }
    if (!f->data) {
        f->data = heap_alloc(RAMFS_MAX_FILE);
        if (!f->data) { return STATUS_NO_MEMORY; }
        memset(f->data, 0, RAMFS_MAX_FILE);
    }
    if (at > f->size) { memset(f->data + f->size, 0, at - f->size); }
    memcpy(f->data + at, data, size); f->size = MAX(f->size, at + size); return STATUS_OK;
}
status_t ramfs_truncate(unsigned node)
{
    if (node >= RAMFS_NODES || !nodes[node].used || nodes[node].directory) { return STATUS_INVALID; }
    heap_free(nodes[node].data); nodes[node].data = NULL; nodes[node].size = 0; return STATUS_OK;
}
status_t ramfs_remove(const char *path)
{
    int n = ramfs_lookup(path); if (n <= 0) { return STATUS_INVALID; }
    for (unsigned i = 1; i < RAMFS_NODES; ++i) {
        if (nodes[i].used && nodes[i].parent == (unsigned)n) { return STATUS_BUSY; }
    }
    heap_free(nodes[n].data); memset(&nodes[n], 0, sizeof(nodes[n])); return STATUS_OK;
}
status_t ramfs_move(const char *from, const char *to)
{
    int n = ramfs_lookup(from); if (n <= 0) { return STATUS_INVALID; }
    char name[RAMFS_NAME]; int parent = walk(to, true, name);
    if (parent < 0 || !nodes[parent].directory) { return STATUS_INVALID; }
    if (child((unsigned)parent, name) >= 0) { return STATUS_EXISTS; }
    for (unsigned at = (unsigned)parent; at; at = nodes[at].parent) {
        if (at == (unsigned)n) { return STATUS_INVALID; }
    }
    nodes[n].parent = (unsigned)parent; memcpy(nodes[n].name, name, strlen(name) + 1);
    return STATUS_OK;
}
status_t ramfs_copy(const char *from, const char *to)
{
    int src = ramfs_lookup(from);
    if (src < 0 || nodes[src].directory) { return STATUS_INVALID; }
    int dst = ramfs_create(to, false); if (dst < 0) { return dst; }
    status_t result = ramfs_write((unsigned)dst, 0, nodes[src].data, nodes[src].size);
    if (result != STATUS_OK) { (void)ramfs_remove(to); }
    return result;
}
