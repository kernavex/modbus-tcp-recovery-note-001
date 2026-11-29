/* Independent socket-API byte observer for selected, privately launched lab processes.
 * No packet headers or TCP sequence numbers. Append once per completed call. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static void record(int fd, const char *op, const unsigned char *data, ssize_t n) {
    int saved = errno;
    struct sockaddr_in local = {0}, remote = {0};
    socklen_t len = sizeof(local);
    const char *dest = getenv("KV_SOCKET_TRACE");
    if (!dest || n <= 0 || n > 240 ||
        getsockname(fd, (struct sockaddr *)&local, &len) != 0 ||
        local.sin_family != AF_INET || ntohl(local.sin_addr.s_addr) != INADDR_LOOPBACK ||
        getpeername(fd, (struct sockaddr *)&remote, &len) != 0) goto done;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    char line[768];
    int pos = snprintf(line, sizeof(line), "%ld.%09ld %ld %u %u %s ",
        ts.tv_sec, ts.tv_nsec, (long)getpid(), ntohs(local.sin_port), ntohs(remote.sin_port), op);
    for (ssize_t i = 0; i < n; ++i)
        pos += snprintf(line+pos, sizeof(line)-pos, "%02x", data[i]);
    line[pos++] = '\n';
    int out = open(dest, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0600);
    if (out >= 0) { (void)write(out, line, pos); close(out); }
done:
    errno = saved;
}
ssize_t send(int fd, const void *buf, size_t len, int flags) {
    static ssize_t (*original)(int,const void *,size_t,int);
    if (!original) original = dlsym(RTLD_NEXT, "send");
    ssize_t n = original(fd,buf,len,flags);
    record(fd,"send",buf,n);
    return n;
}
ssize_t recv(int fd, void *buf, size_t len, int flags) {
    static ssize_t (*original)(int,void *,size_t,int);
    if (!original) original = dlsym(RTLD_NEXT, "recv");
    ssize_t n = original(fd,buf,len,flags);
    record(fd,"recv",buf,n);
    return n;
}
