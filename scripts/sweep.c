/* Barrido de salas: desde el comienzo de la partida, un proceso por destino salta a una sala, pulsa botones al azar y anota si el juego
   se cierra, se cuelga o deja de avanzar, y las rutinas que se ejecutaron sin traducir. Lo compila y lo lanza scripts/sweep.sh.
     sweep <rom> <destinos> <salida> <fotogramas> <semilla> <procesos> <normal|historia|muerte>
   Resultado en <salida> (una línea por destino) y en <salida>.d (registro, raíces y captura de cada uno). */
#include "gba_sys.h"
#include <execinfo.h>
#include <fcntl.h>
#include <setjmp.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

void rt_entry(Cpu *c);
int game_so_load(void);
void sys_report(void) {}

/* direcciones de la versión USA: IWRAM y EWRAM */
enum { ROOM = 0xBF4, MAIN = 0x1002, TRANSITION = 0x10A0, PLAYER = 0x1160 };
enum { MESSAGE = 0x50, SAVE = 0x2A40, HEALTH = SAVE + 0xAA, FLAGS = SAVE + 0x25C };
enum { SETTLE = 100, STUCK = 600, START_LIMIT = 20000 };

static struct { int area, room, x, y, layer, move, face; } dest[4096];
static const char *out, *mode;
static Cpu cpu;
static u32 frames, start, seed, rng, last_count;
static int n_dest, procs, child, id, stuck, max_stuck, task;

static u32 rnd(void) { rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5; return rng; }
static void put16(uint8_t *p, int v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }
static void file_name(char *b, size_t n, const char *ext) { snprintf(b, n, "%s.d/%02X-%02X-%d.%s", out, dest[id].area, dest[id].room, id, ext); }

static void result(const char *what) {
    char b[256];
    int n = snprintf(b, sizeof b, "%02X:%02X destino=%d %s fotograma=%u tarea=%d sala=%02X:%02X parado=%d sitio=%08X\n", dest[id].area, dest[id].room, id, what,
                     sys_frames - start, rt_iwram[MAIN], rt_iwram[ROOM], rt_iwram[ROOM + 1], max_stuck, rt_site);
    int f = open(out, O_WRONLY | O_APPEND | O_CREAT, 0644);
    if (f < 0 || write(f, b, (size_t)n) != n) _exit(2);
    close(f);
}
static void trace(void) { void *bt[60]; backtrace_symbols_fd(bt, backtrace(bt, 60), 2); }
static void on_exit_call(void) { /* el runtime se rinde con exit() */
    trace();
    for (int i = 0; i < 15; i++) fprintf(stderr, "r%d=%08X ", i, cpu.r[i]);
    result("CIERRE");
}
static void on_signal(int s) { result(s == SIGALRM ? "COLGADO" : "CAIDA"); trace(); _exit(1); }

static void warp(void) {
    static const uint8_t items[] = {2, 7, 9, 11, 13, 15, 17, 18, 19, 20, 21, 23, 28, 29, 0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x46, 0x48, 0x49, 0x4A, 0x4B, 0x4C, 0x4D, 0x4E, 0x4F};
    uint8_t *s = rt_ewram + SAVE, *t = rt_iwram + TRANSITION;
    int dying = !strcmp(mode, "muerte");
    memset(s + 0xF2, 0, 34);
    for (unsigned i = 0; i < sizeof items; i++) s[0xF2 + items[i] / 4] |= (uint8_t)(1 << items[i] % 4 * 2);
    s[0xA8] = 3; s[0xAA] = dying ? 2 : 160; s[0xAB] = 160; s[0xAC] = s[0xAD] = 99; s[0xAE] = s[0xAF] = 3;
    s[0xB4] = 2; s[0xB5] = items[1 + rnd() % 12]; s[0xB6] = 0x20; s[0xB7] = dying ? 0x20 : 0x28; /* frascos: vacío y hada */
    put16(s + 0xC0, 900); memset(s + 0x45C, 5, 16); memset(s + 0x46C, 7, 16);
    if (!strcmp(mode, "historia")) { /* progreso al azar: también sale alguna combinación imposible, que cuelga la consola */
        u32 density = 1 + rnd() % 7;
        for (int i = 0; i < 0x1000; i++) { if (rnd() % 8 < density) rt_ewram[FLAGS + i / 8] |= (uint8_t)(1 << i % 8); else rt_ewram[FLAGS + i / 8] &= (uint8_t)~(1 << i % 8); }
        s[8] = (uint8_t)(1 + rnd() % 9);
    }
    t[8] = 1; t[9] = 0; /* sale de la sala: el juego hace el fundido y el cambio */
    t[0xC] = (uint8_t)dest[id].area; t[0xD] = (uint8_t)dest[id].room; t[0xE] = (uint8_t)dest[id].face; t[0xF] = (uint8_t)dest[id].move;
    put16(t + 0x10, dest[id].x); put16(t + 0x12, dest[id].y); t[0x14] = (uint8_t)dest[id].layer;
}

static void become_child(int i) {
    static char alt[65536];
    char b[600];
    child = 1; id = i; start = sys_frames; rng = 54321 + seed * 1000003 + (u32)i * 7919;
    file_name(b, sizeof b, "log");
    int fd = open(b, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    dup2(fd, 2); close(fd);
    file_name(rt_roots_path, sizeof rt_roots_path, "roots");
    stack_t ss = {.ss_sp = alt, .ss_size = sizeof alt};
    sigaltstack(&ss, NULL);
    struct sigaction sa = {.sa_handler = on_signal, .sa_flags = SA_ONSTACK};
    const int sigs[] = {SIGSEGV, SIGABRT, SIGFPE, SIGBUS, SIGILL, SIGALRM};
    for (unsigned k = 0; k < sizeof sigs / sizeof sigs[0]; k++) sigaction(sigs[k], &sa, NULL);
    atexit(on_exit_call);
    warp();
}

static u32 random_keys(u32 f, u32 n) {
    static const u32 dir[] = {16, 32, 64, 128};
    static u32 keys, until;
    if (n < SETTLE) return 0;
    if (rt_iwram[MAIN + 2] == 7 && stuck > 90) return f % 40 < 4 ? 8 : f % 40 > 20 && f % 40 < 24 ? 2 : 0; /* sale del menú */
    if (f < until) return keys;
    u32 k = rnd() % 16;
    until = f + 4 + rnd() % 40;
    if (rt_ewram[MESSAGE] & 0x7F) { until = f + 4; return keys = rnd() & 1; }
    if (k < 9) keys = dir[rnd() & 3];
    else if (k < 11) keys = 1;
    else if (k < 13) keys = 2 | dir[rnd() & 3];
    else if (k < 15) keys = k == 13 ? 256 : 512;
    else { u32 m = rnd() % 12; keys = m < 2 ? 8 : m == 2 ? 4 : 0; }
    return keys;
}

static void on_frame(u32 f) {
    apu_n = 0;
    if (!child) { /* hasta que Link se mueve: START y A alternos */
        static int playing;
        sys_keys = f % 30 < 5 ? (f / 30 % 2 ? 1 : 8) : 0;
        playing = rt_iwram[MAIN] == 2 && rt_iwram[MAIN + 1] == 2 && rt_iwram[MAIN + 2] == 2 && !(rt_ewram[MESSAGE] & 0x7F) ? playing + 1 : 0;
        if (f > START_LIMIT) { fprintf(stderr, "no se llega al comienzo de la partida\n"); exit(2); }
        if (playing < 5) return;
        sys_keys = 0;
        int running = 0;
        for (int i = 0; i < n_dest; i++) {
            if (running >= procs) { wait(NULL); running--; }
            if (!fork()) { become_child(i); return; }
            running++;
        }
        while (wait(NULL) > 0) {}
        exit(0);
    }
    alarm(8);
    u32 n = f - start, count;
    memcpy(&count, rt_iwram + TRANSITION, 4); /* avanza en cada fotograma de juego */
    task = rt_iwram[MAIN]; /* 2: el juego; 3: la pantalla de fin de partida, que no lleva esa cuenta */
    stuck = task == 2 && count == last_count ? stuck + 1 : 0;
    if (stuck > max_stuck) max_stuck = stuck;
    last_count = count;
    if (strcmp(mode, "muerte") && n % 30 == 0) rt_ewram[HEALTH] = 160;
    if (n == 200) { char b[600]; file_name(b, sizeof b, "ppm"); ppu_write_ppm(b); }
    sys_keys = random_keys(f, n);
    if (n >= frames) { result(max_stuck > STUCK ? "ATASCO" : "bien"); _exit(0); }
}

int main(int argc, char **argv) {
    if (argc != 8 || !game_so_load()) return 2;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 2;
    fseek(f, 0, SEEK_END); rt_rom_len = (u32)ftell(f); rewind(f);
    rt_rom = malloc(rt_rom_len);
    if (!rt_rom || fread(rt_rom, 1, rt_rom_len, f) != rt_rom_len) return 2;
    fclose(f);
    if (!(f = fopen(argv[2], "r"))) return 2;
    while (n_dest < 4096 && fscanf(f, "%d %d %d %d %d %d %d", &dest[n_dest].area, &dest[n_dest].room, &dest[n_dest].x, &dest[n_dest].y, &dest[n_dest].layer, &dest[n_dest].move, &dest[n_dest].face) == 7) n_dest++;
    fclose(f);
    out = argv[3]; frames = (u32)atoi(argv[4]); seed = (u32)atoi(argv[5]); procs = atoi(argv[6]); mode = argv[7];
    rt_game_init(getenv("GAME_DIR"), "es");
    save_init("/dev/null/x"); /* sin partida guardada */
    sys_frame_hook = on_frame;
    rt_reset_armed = 1;
    if (setjmp(rt_reset_jb) && child) { result(task == 3 ? "bien" : "REINICIO"); _exit(1); } /* se puede salir del fin de partida */
    sys_init(&cpu);
    rt_entry(&cpu);
    return 0;
}
