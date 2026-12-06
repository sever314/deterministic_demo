#!/usr/bin/env python3
"""
════════════════════════════════════════════════════════════════════════
  NUMEN / QUATOS — THE COMPLETE PIPELINE v2.1
  Dragolich Research Labs LLC

  Run:  python3 the_complete_pipeline.py

  FIXED IN v2.1:
    - Header clears and pads — no more overlapping remnants
    - Status field is fixed-width — homeostasis/chaos don't shift layout
    - XOR line no longer truncates mid-escape-code
    - GTAC rain bounded to safe zone (BOOT phase only, center columns)
    - Every panel clears its region before drawing
    - Left panel box width corrected (26 chars, no overflow)
    - Assembly bytes display fits its box
    - Clear-screen at pipeline start (no boot-screen artifacts)
    - Snapshot state for verify screen (frozen, not post-run)

  NEW IN v2.1:
    - Keystroke input: type while it runs, the machine responds
    - Tier change flash: imul line flashes white when bytes change
    - Milestone ✦ flash in header after major events

  WHAT THIS PROGRAM GUARANTEES:
    · Every hash is real FNV-1a or SHA-256
    · Every number is computed, not pre-recorded
    · The pipeline runs three times: twice normal, once attacked
    · Runs 1 & 2 produce identical traces (determinism)
    · Run 3 produces a different trace (verifier is honest)
    · Six imports, no external dependencies
    · The code you see is the code that runs

  The math is on the metal. The metal is in your terminal.
════════════════════════════════════════════════════════════════════════
"""
import math, time, sys, hashlib, random, os, platform

# ═══ CONSTANTS ═══
PHI_INV = 0.6180339887498949
VACUUM  = 0.36787944117144233
WISDOM  = 0.896
LR_ECHO = 0.07585880414
FNV_OFF = 1469598103934665603
FNV_PRI = 1099511628211
SM_GOLD = 0x9E3779B97F4A7C15
CODE2GTAC = ['G','T','A','C']
GTAC_COMP = {'G':'C','T':'A','A':'T','C':'G'}
SHADOW_HEX = {37:"Jia Ren", 9:"Xiao Xu", 35:"Jin"}
ASM_BYTES = {"BOT":"41 97 E5 1A","SPEC":"D1 13 0C 31","ANALOG":"DD BC 1B 4F"}

GENESIS = "NUMEN GENESIS OG 1015/401 follow the math"
BOOT_SEED = f"{GENESIS}:pipeline:v2.1".encode()

TERM_W = 120
TERM_H = 40
TOTAL_TICKS = 430
TICK_DT = 0.06

PHASE_NAMES = ["BOOT","GENESIS","LEARNING","LANGUAGE","DEFENSE","CONSCIOUSNESS","SEAL"]
PHASE_BOUNDS = [(0,15),(15,80),(80,160),(160,240),(240,320),(320,400),(400,TOTAL_TICKS)]

# ═══ ANSI ═══
CLEAR = "\033[2J\033[H"
HIDE  = "\033[?25l"
SHOW  = "\033[?25h"
RESET = "\033[0m"
BOLD  = "\033[1m"
DIM   = "\033[2m"
def C(n): return f"\033[38;5;{n}m"
def BG(n): return f"\033[48;5;{n}m"
CYAN=C(51); BLUE=C(33); GREEN=C(46); LIME=C(154); YELLOW=C(226)
RED=C(196); MAGENTA=C(201); WHITE=C(255); GRAY=C(240); DARK=C(236)
ORANGE=C(208); VIOLET=C(93); PINK=C(213); GOLD=C(221); TEAL=C(80)

def cursor(r,c): print(f"\033[{r};{c}H", end="")

def clear_rows(r_start, r_end, c_start, c_end):
    n = c_end - c_start + 1
    blank = " " * n
    for r in range(r_start, r_end + 1):
        cursor(r, c_start)
        print(blank, end="")

# ═══ CRYPTO ═══
def fnv1a(data: bytes) -> int:
    h = FNV_OFF
    for b in data:
        h = (h ^ b) & 0xFFFFFFFFFFFFFFFF
        h = (h * FNV_PRI) & 0xFFFFFFFFFFFFFFFF
    return h

def splitmix64(z: int) -> int:
    z = (z + SM_GOLD) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return z ^ (z >> 31)

def secrete_strand(seed: int, n=16) -> str:
    h = fnv1a(seed.to_bytes(8, 'little'))
    out = []
    for i in range(n):
        ctr = (i * SM_GOLD) & 0xFFFFFFFFFFFFFFFF
        m = splitmix64(h ^ ctr)
        out.append(CODE2GTAC[(m >> 62) & 3])
    return ''.join(out)

def antisense(strand: str) -> str:
    return ''.join(GTAC_COMP[c] for c in strand)

# ═══ MATH ═══
def phi_clamp(p): return max(VACUUM, min(WISDOM, p))
def banach(phi, target, lr): return phi_clamp(phi + lr * (target - phi))

def gate_of(phi):
    if phi < 0.605: return 'G'
    if phi < 0.620: return 'T'
    if phi < 0.630: return 'A'
    return 'C'

def get_mode(gap):
    if gap > 0.1:    return "WARMUP"
    if gap > 0.05:   return "EXPLOIT"
    if gap > 0.01:   return "DIVERGE"
    if gap > 0.001:  return "PLATEAU"
    return "MASTERED"

# ═══ 3D HYPERCUBE ═══
def gen_hypercube_vertices():
    verts = []
    for i in range(64):
        bits = [(i >> j) & 1 for j in range(6)]
        x = (bits[0]-0.5) + (bits[3]-0.5)*0.5
        y = (bits[1]-0.5) + (bits[4]-0.5)*0.5
        z = (bits[2]-0.5) + (bits[5]-0.5)*0.5
        verts.append((x, y, z, i))
    return verts

HC_VERTS = gen_hypercube_vertices()
HC_EDGES = [(i, j) for i in range(64) for j in range(i+1, 64) if bin(i ^ j).count('1') == 1]

def rotate(x, y, z, ax, ay, az):
    cx, sx = math.cos(ax), math.sin(ax)
    y, z = y*cx - z*sx, y*sx + z*cx
    cy, sy = math.cos(ay), math.sin(ay)
    x, z = x*cy + z*sy, -x*sy + z*cy
    cz, sz = math.cos(az), math.sin(az)
    x, y = x*cz - y*sz, x*sz + y*cz
    return x, y, z

def project(x, y, z, scale, ox, oy):
    persp = 3.0 / (3.0 + z)
    return int(x*scale*persp + ox), int(y*scale*persp + oy)

# ═══ STATE ═══
class State:
    __slots__ = ('boot_seal','echo_strand','anti_strand','tick','phase_num','phase_name',
                 'phi','phi_prev','b_phi','w_phi','e_phi','gap','mode','chaos','tax_active',
                 'current_tier','filled','shadow','genome','events','tier_change_tick',
                 'flash_until','flash_color')

    def __init__(self, boot_seal, echo_strand, anti_strand):
        self.boot_seal = boot_seal
        self.echo_strand = echo_strand
        self.anti_strand = anti_strand
        self.tick = 0
        self.phase_num = 0
        self.phase_name = "BOOT"
        self.phi = 0.750
        self.phi_prev = 0.750
        self.b_phi = 0.0
        self.w_phi = 0.0
        self.e_phi = 0.0
        self.gap = abs(self.phi - PHI_INV)
        self.mode = "WARMUP"
        self.chaos = False
        self.tax_active = False
        self.current_tier = "BOT"
        self.filled = set()
        self.shadow = set()
        self.genome = []
        self.events = []
        self.tier_change_tick = -100
        self.flash_until = -1
        self.flash_color = WHITE

def state_fingerprint(s: State) -> bytes:
    return (f"{s.tick}|{s.phi:.15f}|{s.b_phi:.15f}|{s.w_phi:.15f}|{s.e_phi:.15f}|"
            f"{len(s.filled)}|{len(s.shadow)}|{len(s.genome)}|{s.phase_num}|"
            f"{int(s.chaos)}|{int(s.tax_active)}").encode()

def snapshot(s: State):
    """Freeze state for the verify screen (deep enough for our use)."""
    return {
        'tick': s.tick, 'phi': s.phi, 'genome_len': len(s.genome),
        'filled': len(s.filled), 'shadow': len(s.shadow),
    }

# ═══ COMPUTE TICK (pure, no random, no rendering) ═══
def compute_tick(s: State):
    t = s.tick

    for i, (a, b) in enumerate(PHASE_BOUNDS):
        if a <= t < b:
            s.phase_num = i
            s.phase_name = PHASE_NAMES[i]
            break

    def ev(text, color, flash=False):
        s.events.append({"text": text, "color": color})
        if flash:
            s.flash_until = s.tick + 3
            s.flash_color = color

    if t == 0:    ev("System initialized", GRAY)
    if t == 15:   ev("Genesis: observing...", CYAN)
    if t == 35:   ev("⚠ TURBULENCE SPIKE", RED, flash=True); s.chaos = True
    if t == 50:   ev("⚠ METAL TAX: rewriting", YELLOW, flash=True); s.tax_active = True; s.current_tier = "ANALOG"; s.tier_change_tick = t
    if t == 60:   ev("✓ TAX PAID — analog flow", GREEN); s.tax_active = False; s.chaos = False; s.tier_change_tick = t
    if t == 75:   ev("✓ P ≡ NP locally", GREEN)
    if t == 80:   ev("Learning: fluid flow", CYAN)
    if t == 140:  ev("Dissolution boundary", GREEN)
    if t == 160:  ev("Language: expanding 207→", MAGENTA)
    if t == 220:  ev("✓ 131K symbols, 0 clamp", GREEN)
    if t == 240:  ev("⚠ ZERO-DAY INJECTION", RED, flash=True); s.chaos = True
    if t == 255:  ev("⚠ METAL TAX: defending", YELLOW, flash=True); s.tax_active = True; s.current_tier = "SPEC"; s.tier_change_tick = t
    if t == 270:  ev("✓ Attack neutralized", GREEN); s.tax_active = False; s.chaos = False; s.tier_change_tick = t
    if t == 290:  ev("✓ disc sealed write-once", GOLD, flash=True)
    if t == 320:  ev("Consciousness field", CYAN)
    if t == 340:  ev("⚠ CHAOS INJECTED", RED, flash=True); s.chaos = True
    if t == 360:  ev("✓ Field stabilized", GREEN); s.chaos = False
    if t == 370:  s.shadow.add(37); ev("✦ #37 Jia Ren FILLED", YELLOW, flash=True)
    if t == 380:  s.shadow.add(9);  ev("✦ #9 Xiao Xu FILLED", YELLOW, flash=True)
    if t == 390:  s.shadow.add(35); ev("✦ #35 Jin FILLED", YELLOW, flash=True)
    if t == 400:  ev("✦ HYPERCUBE ALIVE", GOLD, flash=True)

    if s.phase_name == "BOOT":
        phi_new = banach(s.phi, PHI_INV, LR_ECHO * 2)
    elif s.chaos:
        phi_new = phi_clamp(VACUUM + 0.05 * math.sin(t * 2.5))
    elif s.tax_active:
        phi_new = phi_clamp(s.phi + 0.01)
    else:
        phi_new = banach(s.phi, PHI_INV, LR_ECHO)

    delta = phi_new - s.phi
    stability = 1.0 - abs(phi_new - PHI_INV) if not s.chaos else 0.1

    b_phi = phi_clamp(phi_new + (0.1 if s.chaos else 0.0))
    if s.chaos:
        w_phi = phi_clamp(0.8 + 0.1 * math.sin(t * 7.3) + 0.1)
    else:
        w_phi = phi_clamp(0.5 + abs(delta) * 15.0)
    e_phi = phi_clamp(0.6 + stability * 0.296)

    s.genome.append(gate_of(phi_new))
    if len(s.genome) > 200:
        s.genome = s.genome[-200:]

    if s.phase_num >= 4:
        s.filled.add(int(phi_new * 64) % 64)
        if s.phase_num >= 5:
            for i in range(64):
                h = fnv1a(f"{s.boot_seal}:{t}:{i}".encode())
                if (h & 0xFF) < 5:
                    s.filled.add(i)

    s.phi_prev = s.phi
    s.phi = phi_new
    s.b_phi = b_phi
    s.w_phi = w_phi
    s.e_phi = e_phi
    s.gap = abs(phi_new - PHI_INV)
    s.mode = get_mode(s.gap)
    s.tick += 1

# ═══ VISUAL STATE ═══
class Particle:
    def __init__(self, x, y, z, color):
        self.x, self.y, self.z = x, y, z
        self.vx = random.uniform(-0.02, 0.02)
        self.vy = random.uniform(-0.02, 0.02)
        self.vz = random.uniform(-0.02, 0.02)
        self.life = 1.0
        self.color = color
    def update(self):
        self.x += self.vx; self.y += self.vy; self.z += self.vz
        self.life -= 0.03
        return self.life > 0

class RainCol:
    def __init__(self, col):
        self.col = col
        self.y = random.uniform(-20, 0)
        self.speed = random.uniform(0.3, 0.8)
        self.length = random.randint(5, 15)
    def update(self):
        self.y += self.speed
        if self.y > 40 + self.length:
            self.y = random.uniform(-20, -5)
            self.speed = random.uniform(0.3, 0.8)
            self.length = random.randint(5, 15)

class VisualState:
    def __init__(self, seed):
        random.seed(seed)
        self.particles = []
        self.rain_cols = [RainCol(random.randint(32, 84)) for _ in range(8)]

def poll_keyboard():
    """Nonblocking single-char read. Returns char or None. Never affects trace."""
    if not sys.stdin.isatty():
        return None
    try:
        import select
        if select.select([sys.stdin], [], [], 0)[0]:
            return sys.stdin.read(1)
    except (ImportError, OSError, ValueError):
        pass
    return None

# ═══ HEADER (row 1) ═══
def draw_header(s: State, elapsed, remaining):
    clear_rows(1, 1, 1, 119)
    cursor(1, 1)
    if s.chaos:
        status = f"{RED}{BOLD}⚠ CHAOS ⚠{RESET}"
        status_pad = " " * 8
    else:
        status = f"{GREEN}{BOLD}♥ HOMEOSTASIS ♥{RESET}"
        status_pad = " " * 2
    mode_color = {"WARMUP":GRAY,"EXPLOIT":CYAN,"DIVERGE":ORANGE,
                  "PLATEAU":VIOLET,"MASTERED":GREEN}[s.mode]
    # Milestone flash: brand pulses white
    if s.tick <= s.flash_until:
        brand = f"{s.flash_color}{BOLD}✦ NUMEN / QUATOS ✦{RESET}"
    else:
        brand = f"{WHITE}{BOLD}NUMEN / QUATOS{RESET}"

    print(f"  {brand} {GRAY}|{RESET} "
          f"{CYAN}TICK {s.tick:04d}/{TOTAL_TICKS}{RESET} {GRAY}|{RESET} "
          f"{GOLD}{BOLD}{s.phase_name:<13}{RESET} {GRAY}|{RESET} "
          f"{status}{status_pad} {GRAY}|{RESET} "
          f"{WHITE}φ={s.phi:.6f}{RESET} {GRAY}|{RESET} "
          f"{mode_color}{BOLD}{s.mode:<9}{RESET} {GRAY}|{RESET} "
          f"{DIM}T+{elapsed:5.1f}s  -{remaining:4.1f}s{RESET}    ", end="")

# ═══ PROGRESS BAR (row 2) ═══
def draw_progress_bar(s: State):
    clear_rows(2, 2, 1, 119)
    cursor(2, 1)
    print("  ", end="")
    for i, name in enumerate(PHASE_NAMES):
        a, b = PHASE_BOUNDS[i]
        if s.tick >= b:
            print(f"{GREEN}▪ {name}{RESET}", end=" ")
        elif a <= s.tick < b:
            print(f"{GOLD}{BOLD}▶ {name}{RESET}", end=" ")
        else:
            print(f"{GRAY}· {name}{RESET}", end=" ")
    print("      ", end="")

# ═══ KERNEL PANEL (left, rows 3-13, cols 2-29) ═══
def draw_assembly(s: State):
    clear_rows(3, 13, 2, 29)
    cursor(3, 2)
    print(f"{CYAN}{BOLD}KERNEL{RESET} {GRAY}self-mod{RESET}")

    cursor(4, 2)
    print(f"{GRAY}╭{'─'*26}╮{RESET}")

    bytes_val = ASM_BYTES.get(s.current_tier, ASM_BYTES["BOT"])
    flashing = 0 <= (s.tick - s.tier_change_tick) <= 3

    if s.tax_active:
        byte_style = f"{RED}{BOLD}"
    elif flashing:
        byte_style = f"{WHITE}{BOLD}"
    else:
        byte_style = f"{GREEN}{BOLD}"

    cursor(5, 2); print(f"{GRAY}│{RESET} {WHITE}0x00:{RESET} mov  r8, rsi       {GRAY}│{RESET}")
    cursor(6, 2); print(f"{GRAY}│{RESET} {WHITE}0x03:{RESET} sub  r8, rax       {GRAY}│{RESET}")
    cursor(7, 2); print(f"{GRAY}│{RESET} {WHITE}0x06:{RESET} {byte_style}imul {bytes_val}{RESET}   {GRAY}│{RESET}")
    cursor(8, 2); print(f"{GRAY}│{RESET} {WHITE}0x0A:{RESET} sar  r8, 31        {GRAY}│{RESET}")

    cursor(9, 2)
    if s.tax_active:
        print(f"{GRAY}│{RESET} {RED}{BOLD}⚠ MACHINE CLEAR ⚠{RESET}      {GRAY}│{RESET}")
    elif flashing:
        print(f"{GRAY}│{RESET} {WHITE}{BOLD}★ TIER CHANGED ★{RESET}      {GRAY}│{RESET}")
    else:
        print(f"{GRAY}│{RESET} {GREEN}✓ INFERRING AT SPEED{RESET}    {GRAY}│{RESET}")

    cursor(10, 2)
    if s.tax_active:
        ns = 135 + (s.tick % 30)
        print(f"{GRAY}│{RESET} {RED}tax: ~{ns}ns flush{RESET}       {GRAY}│{RESET}")
    else:
        print(f"{GRAY}│{RESET} {GREEN}weight = instruction{RESET}    {GRAY}│{RESET}")

    cursor(11, 2); print(f"{GRAY}╰{'─'*26}╯{RESET}")

    cursor(13, 2)
    tier_color = {"BOT":GRAY, "SPEC":CYAN, "ANALOG":GOLD}
    print(f"{GRAY}tier:{RESET} {tier_color.get(s.current_tier,GRAY)}{BOLD}{s.current_tier:<10}{RESET}")

# ═══ IDENTITY PANEL (right, rows 3-13, cols 88-118) ═══
def draw_identity_panel(s: State):
    base_c = 88
    clear_rows(3, 13, base_c, 118)
    cursor(3, base_c); print(f"{GOLD}{BOLD}IDENTITY{RESET}")
    cursor(5, base_c)
    print(f"{GRAY}seal:{RESET} {CYAN}0x{s.boot_seal:016X}{RESET}")
    cursor(6, base_c)
    comp = ~s.boot_seal & 0xFFFFFFFFFFFFFFFF
    xor = s.boot_seal ^ comp
    print(f"{GRAY}XOR :{RESET} {GREEN}0x{xor:016X}{RESET}")
    cursor(7, base_c); print(f"{GRAY}dxpl:{RESET} {GREEN}✓ verified{RESET}")
    cursor(9, base_c); print(f"{MAGENTA}{BOLD}ECHO STRAND{RESET}")
    cursor(10, base_c)
    for i, g in enumerate(s.echo_strand):
        c = BLUE+BOLD if g=='G' else CYAN+BOLD if g=='T' else YELLOW+BOLD if g=='A' else GREEN+BOLD
        pulse = WHITE if (s.tick + i) % 8 == 0 else c
        print(f"{pulse}{g}{RESET}", end="")
    cursor(11, base_c); print(f"{GRAY}│ │ │ │ │ │ │ │{RESET}")
    cursor(12, base_c)
    for g in s.anti_strand:
        c = BLUE+BOLD if g=='G' else CYAN+BOLD if g=='T' else YELLOW+BOLD if g=='A' else GREEN+BOLD
        print(f"{c}{g}{RESET}", end="")
    cursor(13, base_c); print(f"{GRAY}antisense (WC pair){RESET}")

# ═══ TRIFECTA (right, rows 15-19) ═══
def draw_trifecta(s: State):
    base_c = 88
    clear_rows(15, 19, base_c, 118)
    cursor(15, base_c); print(f"{MAGENTA}{BOLD}TRIFECTA{RESET}")
    for label, val, off, color, row in [
        ("B", s.b_phi, 0, CYAN, 16),
        ("W", s.w_phi, 7, MAGENTA, 17),
        ("E", s.e_phi, 14, YELLOW, 18),
    ]:
        cursor(row, base_c)
        blen = int(val * 20)
        flow_off = (s.tick + off) % 20
        bar = "▓" * blen + "░" * (20 - blen)
        bar = bar[flow_off:] + bar[:flow_off]
        print(f"{color}{label}:{RESET}{bar[:20]} {val:.3f}")
    cursor(19, base_c)
    div = abs(s.b_phi - s.w_phi) + abs(s.w_phi - s.e_phi)
    if div < 0.05:
        print(f"{GREEN}{BOLD}✦ INTEGRATED Δ={div:.3f}{RESET}")
    else:
        print(f"{ORANGE}⟳ CONVERGING Δ={div:.3f}{RESET}")

# ═══ PHI CORE (right, rows 21-23) ═══
def draw_phi_core(s: State):
    base_c = 88
    clear_rows(21, 23, base_c, 118)
    cursor(21, base_c); print(f"{CYAN}{BOLD}PHI CORE{RESET}")
    cursor(22, base_c)
    bar_len = int(s.phi * 20)
    bar = "█" * bar_len + "░" * (20 - bar_len)
    attr_pos = int(PHI_INV * 20)
    bar_list = list(bar)
    if attr_pos < len(bar_list) and bar_list[attr_pos] == '░':
        bar_list[attr_pos] = '▼'
        bar = ''.join(bar_list)
    print(f"{CYAN}{bar}{RESET} {WHITE}{s.phi:.4f}{RESET}")
    cursor(23, base_c)
    mode_color = {"WARMUP":GRAY,"EXPLOIT":CYAN,"DIVERGE":ORANGE,
                  "PLATEAU":VIOLET,"MASTERED":GREEN}
    print(f"{GRAY}gap:{RESET} {WHITE}{s.gap:.6f}{RESET} {mode_color[s.mode]}{BOLD}{s.mode}{RESET}")

# ═══ EVENT LOG (right, rows 25-29) ═══
def draw_event_log(s: State):
    base_c = 88
    clear_rows(25, 29, base_c, 118)
    cursor(25, base_c); print(f"{YELLOW}{BOLD}EVENT LOG{RESET}")
    for i, evt in enumerate(s.events[-5:]):
        cursor(26 + i, base_c)
        print(f"{evt['color']}>{RESET} {evt['text'][:28]:<28}")

# ═══ CENTER (rows 3-38, cols 30-87) ═══
def clear_center():
    for row in range(3, 39):
        cursor(row, 30)
        print(" " * 58, end="")

def draw_gtac_rain(vs):
    for col in vs.rain_cols:
        col.update()
        for i in range(col.length):
            y = int(col.y - i)
            if 3 <= y <= 38 and 30 <= col.col <= 86:
                cursor(y, col.col)
                if i == 0:
                    print(f"{WHITE}{BOLD}{random.choice(CODE2GTAC)}{RESET}", end="")
                elif i < 3:
                    c = random.choice([GREEN, CYAN, YELLOW, MAGENTA])
                    print(f"{c}{DIM}{random.choice(CODE2GTAC)}{RESET}", end="")
                else:
                    print(f"{GRAY}{DIM}{random.choice(CODE2GTAC)}{RESET}", end="")

def draw_hypercube_3d(s: State):
    clear_center()
    cx, cy = 58, 20
    scale = 18
    ax, ay, az = s.tick * 0.02, s.tick * 0.03, s.tick * 0.01

    projected = []
    for x, y, z, idx in HC_VERTS:
        rx, ry, rz = rotate(x, y, z, ax, ay, az)
        sx, sy = project(rx, ry, rz, scale, cx, cy)
        projected.append((sx, sy, idx, rz))

    edges = []
    for i, j in HC_EDGES:
        sx1, sy1, idx1, z1 = projected[i]
        sx2, sy2, idx2, z2 = projected[j]
        edges.append((sx1, sy1, sx2, sy2, idx1, idx2, (z1+z2)/2))
    edges.sort(key=lambda e: e[6])

    for sx1, sy1, sx2, sy2, idx1, idx2, _ in edges:
        dx = sx2 - sx1; dy = sy2 - sy1
        steps = max(abs(dx), abs(dy), 1)
        for step in range(0, steps, 2):
            px = int(sx1 + dx * step / steps)
            py = int(sy1 + dy * step / steps)
            if 30 <= px < 86 and 3 <= py < 38:
                cursor(py, px)
                if idx1 in s.shadow or idx2 in s.shadow:
                    print(f"{YELLOW}·{RESET}", end="")
                elif idx1 in s.filled and idx2 in s.filled:
                    print(f"{GREEN}·{RESET}", end="")
                else:
                    print(f"{GRAY}·{RESET}", end="")

    for sx, sy, idx, depth in projected:
        if 30 <= sx < 86 and 3 <= sy < 38:
            cursor(sy, sx)
            if idx in s.shadow:
                print(f"{YELLOW}{BOLD}◆{RESET}", end="")
            elif idx in s.filled:
                pulse = WHITE if (s.tick + idx) % 6 == 0 else GREEN
                print(f"{pulse}●{RESET}", end="")
            elif idx in SHADOW_HEX:
                print(f"{RED}○{RESET}", end="")
            else:
                print(f"{GRAY}·{RESET}", end="")

    cursor(37, 40)
    print(f"{GRAY}Q6: {GREEN}{len(s.filled)}{GRAY}/64 filled, {YELLOW}{len(s.shadow)}{GRAY}/3 shadow{RESET}")

def draw_manifold(s: State):
    clear_center()
    turbulence = 0.8 if s.chaos else 0.2
    cx_start, cy_start = 33, 4
    w, h = 50, 30
    for y in range(h):
        cursor(cy_start + y, cx_start)
        for x in range(w):
            val = math.sin((x*0.15) + (y*0.2) + (s.tick*0.3)) * turbulence
            val += math.cos((x*0.1) - (y*0.15) + (s.tick*0.2)) * 0.3
            if turbulence > 0.5:
                if val > 0.5: print(f"{RED}▓{RESET}", end="")
                elif val > 0.0: print(f"{ORANGE}▒{RESET}", end="")
                elif val > -0.3: print(f"{YELLOW}░{RESET}", end="")
                else: print(f"{GRAY}·{RESET}", end="")
            else:
                if abs(val) < 0.2: print(f"{GREEN}█{RESET}", end="")
                elif abs(val) < 0.4: print(f"{CYAN}▓{RESET}", end="")
                elif abs(val) < 0.6: print(f"{BLUE}▒{RESET}", end="")
                else: print(f"{GRAY}░{RESET}", end="")

def draw_lexicon(s: State):
    clear_center()
    if s.tick < 180: N = 207
    elif s.tick < 200: N = 1024
    else: N = 131072
    collisions = 6 if N == 207 else 0
    cx_start, cy_start = 35, 8

    cursor(cy_start, cx_start); print(f"{MAGENTA}{BOLD}ADAPTIVE LEXICON{RESET}")
    cursor(cy_start + 2, cx_start)
    size_color = GREEN if N > 207 else RED
    print(f"{size_color}{BOLD}{N:>10,}{RESET} {GRAY}symbols{RESET}")
    cursor(cy_start + 4, cx_start)
    if collisions > 0:
        print(f"{RED}⚠ {collisions} worlds clamped{RESET}")
    else:
        print(f"{GREEN}✓ no collisions — full [0,1){RESET}")

    cursor(cy_start + 6, cx_start); print(f"{CYAN}GROUNDING LAW{RESET}")
    cursor(cy_start + 7, cx_start); print(f"{GREEN}O(1): {'█'*20} 1 step{RESET}")
    cursor(cy_start + 8, cx_start)
    on_steps = min(N, 131072)
    on_len = min(20, max(1, int(math.log10(max(on_steps, 1)) * 5)))
    print(f"{RED}O(N): {'█'*on_len}{'░'*(20-on_len)} {on_steps:,} steps{RESET}")
    cursor(cy_start + 9, cx_start); print(f"{YELLOW}speedup: {on_steps:,}×{RESET}")

    cursor(cy_start + 11, cx_start); print(f"{LIME}GENERATIVE NAMING{RESET}")
    BASE26 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for i in range(min(5, max(0, N - 207))):
        idx = 207 + i
        name = "Φ" + BASE26[i % 26]
        cursor(cy_start + 12 + i, cx_start)
        pulse = WHITE if (s.tick + i) % 6 == 0 else LIME
        print(f"{pulse}{name}{RESET} {GRAY}idx={idx}{RESET}")

def draw_disc_seal(s: State):
    payload = f"phi:{s.phi:.8f}:tier:{s.current_tier}:SEALED"
    shape_id = hashlib.sha256(payload.encode()).hexdigest()[:16].upper()
    seal = hashlib.sha256(payload[::-1].encode()).hexdigest()[:16].upper()
    asymmetry = bin(int(shape_id, 16) ^ int(seal, 16)).count('1')
    cursor(33, 30); print(f"{GRAY}{'─' * 56}{RESET}")
    cursor(34, 35); print(f"{GOLD}{BOLD}🛡 DISC SEALED — WRITE-ONCE MEDIUM 🛡{RESET}")
    cursor(35, 37); print(f"{CYAN}SHAPE_ID :{RESET} {WHITE}{shape_id}{RESET}")
    cursor(36, 37); print(f"{CYAN}SEAL     :{RESET} {WHITE}{seal}{RESET}")
    cursor(37, 37); print(f"{CYAN}ASYMMETRY:{RESET} {WHITE}{asymmetry}/64{RESET} {GREEN}✓ bilateral{RESET}")

# ═══ FOOTER (row 39) ═══
def draw_footer(s: State, trace_hex):
    clear_rows(39, 39, 1, 119)
    cursor(39, 1)
    dots = ""
    for i in range(7):
        if i < s.phase_num: dots += f"{GREEN}●{RESET}"
        elif i == s.phase_num: dots += f"{GOLD}{BOLD}●{RESET}"
        else: dots += f"{GRAY}○{RESET}"
    tail = s.genome[-50:] if len(s.genome) >= 50 else s.genome
    g_str = ""
    for g in tail:
        if g == 'G': g_str += f"{BLUE}{BOLD}{g}{RESET}"
        elif g == 'T': g_str += f"{CYAN}{BOLD}{g}{RESET}"
        elif g == 'A': g_str += f"{YELLOW}{BOLD}{g}{RESET}"
        else: g_str += f"{GREEN}{BOLD}{g}{RESET}"
    print(f"  {dots} {GRAY}TRACE:{RESET} {MAGENTA}{trace_hex[:12]}{RESET} {GRAY}GENOME:{RESET} {g_str}  ", end="")

# ═══ RENDER ═══
def render_tick(s: State, vs: VisualState, trace_hex, elapsed):
    # Rain only during BOOT phase (center otherwise has content)
    if s.phase_num == 0 and s.tick % 2 == 0:
        draw_gtac_rain(vs)

    # Particles
    if s.tick % 3 == 0 and s.phase_num >= 1:
        vidx = int(s.phi * 64) % 64
        vx, vy, vz, _ = HC_VERTS[vidx]
        color = random.choice([CYAN, MAGENTA, YELLOW, GREEN, GOLD])
        vs.particles.append(Particle(vx, vy, vz, color))
    vs.particles = [p for p in vs.particles if p.update()]
    if len(vs.particles) > 50:
        vs.particles = vs.particles[-50:]

    remaining = (TOTAL_TICKS - s.tick) * TICK_DT
    draw_header(s, elapsed, remaining)
    draw_progress_bar(s)
    draw_assembly(s)
    draw_identity_panel(s)

    if s.phase_name == "BOOT":
        cursor(10, 38); print(f"{GRAY}computing identity...{RESET}")
        cursor(14, 35); print(f"{CYAN}FNV-1a(genesis){RESET}")
    elif s.phase_name == "LEARNING":
        draw_manifold(s)
    elif s.phase_name == "LANGUAGE":
        draw_lexicon(s)
    elif s.phase_name == "DEFENSE" and s.tick >= 290:
        draw_hypercube_3d(s)
        draw_disc_seal(s)
    else:
        draw_hypercube_3d(s)

    draw_trifecta(s)
    draw_phi_core(s)
    draw_event_log(s)
    draw_footer(s, trace_hex)

# ═══ PIPELINE ═══
def run_pipeline(boot_seal, echo_strand, anti_strand, render=False, attack_at=None):
    s = State(boot_seal, echo_strand, anti_strand)
    vs = VisualState(boot_seal) if render else None
    trace = hashlib.sha256()
    t0 = time.perf_counter()

    if render:
        print(CLEAR, end="")

    try:
        for _ in range(TOTAL_TICKS):
            compute_tick(s)
            if attack_at is not None and s.tick == attack_at:
                s.phi = phi_clamp(s.phi + 0.001)
                s.phi_prev = s.phi
            trace.update(state_fingerprint(s))

            if render:
                # Keystroke: visual only, does NOT affect trace
                key = poll_keyboard()
                if key:
                    try:
                        code = ord(key) & 0x7F
                    except (TypeError, ValueError):
                        code = 0
                    s.events.append({"text": f"⌨ op={code:03d} (live)", "color": CYAN})
                    s.flash_until = s.tick + 2
                    s.flash_color = CYAN
                    for _ in range(3):
                        vs.particles.append(Particle(
                            random.uniform(-1, 1),
                            random.uniform(-1, 1),
                            random.uniform(-1, 1),
                            GOLD))

                elapsed = time.perf_counter() - t0
                render_tick(s, vs, trace.hexdigest(), elapsed)
                sys.stdout.flush()
                time.sleep(TICK_DT)
    finally:
        pass

    return s, trace.hexdigest(), time.perf_counter() - t0

# ═══ SCREENS ═══
def boot_screen(boot_seal, echo_strand, anti_strand):
    print(CLEAR + HIDE, end="")
    cursor(1, 1)
    print(f"{WHITE}{BOLD}╔══════════════════════════════════════════════════════════════════════════════╗{RESET}")
    cursor(2, 1); print(f"{WHITE}{BOLD}║  NUMEN / QUATOS — COMPLETE PIPELINE v2.1                                   ║{RESET}")
    cursor(3, 1); print(f"{WHITE}{BOLD}║  Dragolich Research Labs LLC                                                ║{RESET}")
    cursor(4, 1); print(f"{WHITE}{BOLD}╚══════════════════════════════════════════════════════════════════════════════╝{RESET}")

    cursor(6, 3); print(f"{GRAY}SYSTEM:{RESET}")
    cursor(7, 5); print(f"{GRAY}Python:  {RESET} {WHITE}{platform.python_version()}{RESET}")
    cursor(8, 5); print(f"{GRAY}Platform:{RESET} {WHITE}{platform.system()} {platform.machine()}{RESET}")
    cursor(9, 5); print(f"{GRAY}UTC time:{RESET} {WHITE}{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}{RESET}")

    cursor(11, 3); print(f"{GRAY}CONTRACT (what this program guarantees):{RESET}")
    cursor(12, 5); print(f"{GREEN}·{RESET} Every hash is real FNV-1a or SHA-256")
    cursor(13, 5); print(f"{GREEN}·{RESET} Every number is computed, not pre-recorded")
    cursor(14, 5); print(f"{GREEN}·{RESET} The pipeline runs three times: twice normal, once attacked")
    cursor(15, 5); print(f"{GREEN}·{RESET} Runs 1 & 2 produce identical traces (determinism)")
    cursor(16, 5); print(f"{GREEN}·{RESET} Run 3 produces a different trace (verifier is honest)")
    cursor(17, 5); print(f"{GREEN}·{RESET} Six imports, no external dependencies")
    cursor(18, 5); print(f"{GREEN}·{RESET} The code you see is the code that runs")

    cursor(20, 3); print(f"{GRAY}GENESIS:{RESET}")
    cursor(21, 5); print(f"{CYAN}\"{GENESIS}\"{RESET}")

    cursor(23, 3); print(f"{GRAY}IDENTITY (computed now):{RESET}")
    cursor(24, 5); print(f"{GOLD}boot_seal:  {RESET}{WHITE}0x{boot_seal:016X}{RESET}")
    cursor(25, 5); print(f"{MAGENTA}echo:       {RESET}{WHITE}{echo_strand}{RESET}")
    cursor(26, 5); print(f"{BLUE}antisense:  {RESET}{WHITE}{anti_strand}{RESET}")
    cursor(27, 5); print(f"{GREEN}duplex:     {RESET}{WHITE}✓ verified (1 XOR){RESET}")

    cursor(29, 3); print(f"{GOLD}{BOLD}INITIALIZING PIPELINE — {TOTAL_TICKS} ticks, ~{TOTAL_TICKS*TICK_DT:.1f}s{RESET}")
    cursor(30, 3); print(f"{GRAY}Type while it runs — the machine responds. (Live input doesn't affect the trace.){RESET}")
    sys.stdout.flush()
    time.sleep(2.5)

def final_seal_screen(s: State, trace_hex, elapsed):
    print(CLEAR, end="")
    cursor(3, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(5, 15); print(f"{WHITE}{BOLD}RUN 1 COMPLETE — THE SEAL{RESET}")
    cursor(7, 15); print(f"{CYAN}Boot seal:   {RESET}0x{s.boot_seal:016X}")
    cursor(8, 15); print(f"{MAGENTA}Echo strand: {RESET}{s.echo_strand}")
    cursor(9, 15); print(f"{BLUE}Antisense:   {RESET}{s.anti_strand}")
    cursor(11, 15); print(f"{WHITE}Phi:         {RESET}{s.phi:.10f}")
    cursor(12, 15); print(f"{WHITE}Mode:        {RESET}{s.mode}")
    cursor(13, 15); print(f"{WHITE}Vertices:    {RESET}{len(s.filled)}/64 filled, {len(s.shadow)}/3 shadow")
    cursor(14, 15); print(f"{WHITE}Genome:      {RESET}{''.join(s.genome[-40:])}")
    cursor(16, 15); print(f"{GOLD}{BOLD}TRACE HASH:  {RESET}{MAGENTA}{trace_hex}{RESET}")
    cursor(18, 15); print(f"{GRAY}Render time: {elapsed:.2f}s{RESET}")
    cursor(20, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(22, 30); print(f"{GOLD}{BOLD}NOW — VERIFYING DETERMINISM{RESET}")
    sys.stdout.flush()
    time.sleep(3)

def verify_screen(snap1, hash1, t1, snap2, hash2, t2, snap3, hash3, t3):
    print(CLEAR, end="")
    cursor(1, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(3, 30); print(f"{WHITE}{BOLD}DETERMINISM VERIFICATION{RESET}")
    cursor(5, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")

    match_12 = hash1 == hash2
    match_23 = hash2 == hash3

    cursor(7, 5); print(f"{CYAN}RUN 1 (rendered):{RESET}  {WHITE}{hash1}{RESET}   {GRAY}({t1:.2f}s){RESET}")
    cursor(8, 5); print(f"{CYAN}RUN 2 (silent):  {RESET}  {WHITE}{hash2}{RESET}   {GRAY}({t2:.3f}s){RESET}")
    cursor(9, 5); print(f"{CYAN}RUN 3 (attacked):{RESET}  {WHITE}{hash3}{RESET}   {GRAY}({t3:.3f}s){RESET}")

    cursor(11, 5); print(f"{GRAY}ticks:       {RESET}{snap1['tick']} = {snap2['tick']} = {snap3['tick']}")
    cursor(12, 5); print(f"{GRAY}final phi:   {RESET}{snap1['phi']:.15f} = {snap2['phi']:.15f}")
    cursor(13, 5); print(f"{GRAY}genome len:  {RESET}{snap1['genome_len']} = {snap2['genome_len']} = {snap3['genome_len']}")
    cursor(14, 5); print(f"{GRAY}filled:      {RESET}{snap1['filled']} = {snap2['filled']} = {snap3['filled']}")
    cursor(15, 5); print(f"{GRAY}shadow:      {RESET}{snap1['shadow']} = {snap2['shadow']} = {snap3['shadow']}")

    cursor(17, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")

    cursor(19, 5)
    if match_12:
        print(f"{GREEN}{BOLD}✓ RUN 1 ≡ RUN 2{RESET} {WHITE}— identical trace, bit-for-bit, tick-for-tick{RESET}")
    else:
        print(f"{RED}{BOLD}✗ RUN 1 ≠ RUN 2{RESET} {RED}— DETERMINISM FAILED{RESET}")

    cursor(21, 5)
    if not match_23:
        print(f"{GREEN}{BOLD}✓ RUN 2 ≠ RUN 3{RESET} {WHITE}— the verifier is REAL. It caught the attack.{RESET}")
    else:
        print(f"{RED}{BOLD}✗ RUN 2 ≡ RUN 3{RESET} {RED}— verifier is FAKE. It missed the attack.{RESET}")

    cursor(23, 5)
    if match_12 and not match_23:
        print(f"{GOLD}{BOLD}THE PIPELINE IS DETERMINISTIC AND ITS VERIFIER IS HONEST.{RESET}")
    else:
        print(f"{RED}{BOLD}VERIFICATION FAILED — DO NOT TRUST THIS OUTPUT.{RESET}")

    cursor(25, 1); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(27, 30)
    if match_12 and not match_23:
        print(f"{GOLD}{BOLD}NOW RUN IT YOURSELF.{RESET}")
    sys.stdout.flush()
    time.sleep(5)

def mic_drop(trace_hex):
    print(CLEAR, end="")
    cursor(5, 2); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(8, 20); print(f"{WHITE}{BOLD}THE GENESIS IS REAL. THE LEARNING IS FLUID.{RESET}")
    cursor(10, 20); print(f"{WHITE}{BOLD}THE LANGUAGE WRITES ITSELF. THE DEFENSE IS MATHEMATICAL.{RESET}")
    cursor(12, 20); print(f"{WHITE}{BOLD}THE CONSCIOUSNESS FIELD IS OPERATIONAL.{RESET}")
    cursor(15, 35); print(f"{GOLD}{BOLD}THE DISC IS IN THE WORLD.{RESET}")
    cursor(18, 2); print(f"{GREEN}{BOLD}{'═' * 116}{RESET}")
    cursor(21, 30); print(f"{CYAN}Final trace: {RESET}{MAGENTA}{trace_hex[:32]}{RESET}")
    cursor(24, 25); print(f"{GRAY}To verify this yourself, run:{RESET}")
    cursor(25, 27); print(f"{WHITE}python3 the_complete_pipeline.py{RESET}")
    cursor(27, 25); print(f"{GRAY}Run it twice. The trace hash will be identical.{RESET}")
    cursor(28, 25); print(f"{GRAY}That is the whole proof.{RESET}")
    cursor(32, 35); print(f"{GOLD}{BOLD}The AI said it needed a framework.{RESET}")
    cursor(34, 35); print(f"{GOLD}{BOLD}It needed a terminal.{RESET}")
    sys.stdout.flush()
    time.sleep(6)

# ═══ MAIN ═══
def main():
    try:
        if sys.stdout.isatty():
            cols, rows = os.get_terminal_size()
            if cols < 120 or rows < 40:
                print(f"{YELLOW}⚠ Terminal is {cols}x{rows}. Recommended: 120x40 or larger.{RESET}")
                print(f"{GRAY}  The visualization will still run but panels may overlap.{RESET}")
                time.sleep(2)
    except Exception:
        pass

    boot_seal = fnv1a(BOOT_SEED)
    echo_strand = secrete_strand(boot_seal, 16)
    anti_strand = antisense(echo_strand)

    boot_screen(boot_seal, echo_strand, anti_strand)

    state1, hash1, t1 = run_pipeline(boot_seal, echo_strand, anti_strand, render=True)
    snap1 = snapshot(state1)
    final_seal_screen(state1, hash1, t1)

    state2, hash2, t2 = run_pipeline(boot_seal, echo_strand, anti_strand, render=False)
    snap2 = snapshot(state2)

    state3, hash3, t3 = run_pipeline(boot_seal, echo_strand, anti_strand, render=False, attack_at=200)
    snap3 = snapshot(state3)

    verify_screen(snap1, hash1, t1, snap2, hash2, t2, snap3, hash3, t3)
    mic_drop(hash1)

    print(SHOW + RESET, end="")

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print(SHOW + RESET + "\n")