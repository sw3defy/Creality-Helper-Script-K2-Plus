/* Benchmark fixture only. Never installed or used for integrity decisions. */
#define _GNU_SOURCE
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <limits.h>
#include <time.h>

/* Offline Linux prototype; OpenSSL EVP is linked only for this experiment. */
typedef struct evp_md_ctx_st EVP_MD_CTX;
typedef struct evp_md_st EVP_MD;
extern EVP_MD_CTX *EVP_MD_CTX_new(void);
extern void EVP_MD_CTX_free(EVP_MD_CTX *);
extern const EVP_MD *EVP_sha256(void);
extern int EVP_DigestInit_ex(EVP_MD_CTX *, const EVP_MD *, void *);
extern int EVP_DigestUpdate(EVP_MD_CTX *, const void *, size_t);
extern int EVP_DigestFinal_ex(EVP_MD_CTX *, unsigned char *, unsigned int *);

static EVP_MD_CTX *ctx;
static unsigned char buffer[1048576];
static void fail(void) { fputs("inventory failed\n", stderr); exit(2); }
static int64_t ns(struct timespec t) { return (int64_t)t.tv_sec*1000000000 + t.tv_nsec; }
static int same(const struct stat *a, const struct stat *b) {
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino &&
        a->st_mode==b->st_mode && a->st_uid==b->st_uid && a->st_gid==b->st_gid &&
        a->st_nlink==b->st_nlink && a->st_size==b->st_size &&
        ns(a->st_mtim)==ns(b->st_mtim) && ns(a->st_ctim)==ns(b->st_ctim);
}
static int same_object(const struct stat *a, const struct stat *b) {
    return a->st_dev==b->st_dev && a->st_ino==b->st_ino &&
        a->st_mode==b->st_mode && a->st_uid==b->st_uid && a->st_gid==b->st_gid;
}
static void record(char type, const char *path, const struct stat *s,
                   const char *digest, const char *target) {
    printf("%c %u %u %u %llu %llu %u %llu %lld %lld %lld %s",
        type, (unsigned)(s->st_mode & 07777), (unsigned)s->st_uid,
        (unsigned)s->st_gid, (unsigned long long)s->st_dev,
        (unsigned long long)s->st_ino, (unsigned)s->st_mode,
        (unsigned long long)s->st_nlink, (long long)s->st_size,
        (long long)ns(s->st_mtim), (long long)ns(s->st_ctim), digest);
    putchar(0); fwrite(path, 1, strlen(path), stdout); putchar(0);
    fwrite(target, 1, strlen(target), stdout); putchar(0);
    if (ferror(stdout)) fail();
}
#include <dirent.h>
static void walk(int fd, const char *path) {
    struct stat start, end;
    if (fstat(fd, &start) || !S_ISDIR(start.st_mode)) fail();
    record('d', path, &start, "-", "");
    int copy = dup(fd);
    if (copy < 0) fail();
    DIR *dir = fdopendir(copy);
    if (!dir) fail();
    for (;;) {
        errno = 0;
        struct dirent *entry = readdir(dir);
        if (!entry) { if (errno) fail(); break; }
        const char *name = entry->d_name;
        if (!strcmp(name, ".") || !strcmp(name, "..")) continue;
        char child[PATH_MAX];
        int n = snprintf(child, sizeof(child), "%s/%s", path, name);
        if (n < 0 || (size_t)n >= sizeof(child)) fail();
        struct stat before, opened, after;
        int hint = entry->d_type == DT_REG;
        if (!hint && fstatat(fd, name, &before, AT_SYMLINK_NOFOLLOW)) fail();
        if (!hint && S_ISDIR(before.st_mode)) {
            int sub = openat(fd, name, O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
            if (sub < 0 || fstat(sub, &opened) || !same(&before, &opened)) fail();
            walk(sub, child);
            if (fstatat(fd, name, &after, AT_SYMLINK_NOFOLLOW) ||
                    !same_object(&opened, &after)) fail();
            close(sub);
        } else if (hint || S_ISREG(before.st_mode)) {
            int f = openat(fd, name, O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
            if (f < 0 || fstat(f, &opened) || !S_ISREG(opened.st_mode) ||
                    (!hint && !same(&before, &opened))) fail();
            if (EVP_DigestInit_ex(ctx, EVP_sha256(), NULL) != 1) fail();
            for (;;) {
                ssize_t count = read(f, buffer, sizeof(buffer));
                if (count < 0) { if (errno == EINTR) continue; fail(); }
                if (!count) break;
                if (EVP_DigestUpdate(ctx, buffer, (size_t)count) != 1) fail();
            }
            unsigned char hash[64]; unsigned int len = 0;
            if (EVP_DigestFinal_ex(ctx, hash, &len) != 1 || len != 32 ||
                    fstat(f, &after) || !same(&opened, &after)) fail();
            close(f);
            char hex[65];
            for (unsigned int i=0; i<32; ++i) sprintf(hex+2*i, "%02x", hash[i]);
            hex[64]=0;
            record('f', child, &after, hex, "");
        } else if (S_ISLNK(before.st_mode)) {
            char target[PATH_MAX];
            ssize_t len = readlinkat(fd, name, target, sizeof(target)-1);
            if (len < 0 || len >= (ssize_t)sizeof(target)-1 ||
                    fstatat(fd, name, &after, AT_SYMLINK_NOFOLLOW) ||
                    !same(&before, &after)) fail();
            target[len]=0;
            record('l', child, &after, "-", target);
        } else {
            record('x', child, &before, "-", "");
        }
    }
    if (closedir(dir) || fstat(fd, &end) || !same(&start, &end)) fail();
}
int main(int argc, char **argv) {
    if (argc != 2 || argv[1][0] != '/' || strlen(argv[1]) >= PATH_MAX) fail();
    char path[PATH_MAX]; strcpy(path, argv[1]);
    int fds[PATH_MAX/2], depth=1;
    char *names[PATH_MAX/2];
    fds[0] = open("/", O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    if (fds[0] < 0) fail();
    char *save=NULL, *part=strtok_r(path, "/", &save);
    while (part) {
        struct stat before, after;
        if (depth >= PATH_MAX/2 || !strcmp(part,".") || !strcmp(part,"..") ||
            fstatat(fds[depth-1], part, &before, AT_SYMLINK_NOFOLLOW) ||
            !S_ISDIR(before.st_mode)) fail();
        int f=openat(fds[depth-1],part,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        if (f<0 || fstat(f,&after) || !same(&before,&after)) fail();
        names[depth-1]=part; fds[depth++]=f;
        part=strtok_r(NULL,"/",&save);
    }
    ctx=EVP_MD_CTX_new(); if (!ctx) fail();
    walk(fds[depth-1],argv[1]);
    for (int i=depth-1; i>0; --i) {
        struct stat a,b;
        if (fstat(fds[i],&a) || fstatat(fds[i-1],names[i-1],&b,AT_SYMLINK_NOFOLLOW)
                || !same_object(&a,&b)) fail();
        close(fds[i]);
    }
    close(fds[0]); EVP_MD_CTX_free(ctx);
    if (fflush(stdout) || ferror(stdout)) fail();
    return 0;
}
