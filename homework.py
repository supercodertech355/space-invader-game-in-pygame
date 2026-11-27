"""
ALIEN SHOOTER - a pygame game
-----------------------------
Shoot aliens down from your spaceship using missiles.
 - 30 levels
 - 5 aliens on screen at once, appearing at random spots
 - 3 lives

Controls:
    LEFT / RIGHT  or  A / D   move
    SPACE                     fire missile
    P                         pause
    ESC                       quit

Install:  pip install pygame
Run:      python alien_shooter.py
"""

import math
import random
import sys

import pygame

# ---------------------------------------------------------------- settings
WIDTH, HEIGHT = 800, 700
FPS = 60
MAX_LEVEL = 30
START_LIVES = 3
ALIENS_ON_SCREEN = 5

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (235, 60, 60)
YELLOW = (255, 220, 70)
ORANGE = (255, 150, 40)
CYAN = (80, 220, 255)
GREEN = (90, 235, 120)
PURPLE = (190, 110, 255)
PINK = (255, 110, 190)
ALIEN_COLORS = [GREEN, PURPLE, PINK, CYAN, ORANGE]


def kills_needed(level):
    """How many aliens you must destroy to clear a level."""
    return 6 + level * 2  # level 1 -> 8 ... level 30 -> 66


def alien_speed(level):
    """Downward speed of aliens in pixels / second."""
    return 35 + level * 4.5  # level 1 -> ~40 ... level 30 -> ~170


# ---------------------------------------------------------------- entities
class Player:
    W, H = 50, 50

    def __init__(self):
        self.x = WIDTH / 2
        self.y = HEIGHT - 60
        self.speed = 420
        self.cooldown = 0.0
        self.invulnerable = 0.0

    @property
    def rect(self):
        return pygame.Rect(self.x - self.W / 2, self.y - self.H / 2, self.W, self.H)

    def update(self, dt, keys):
        dx = 0
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            dx += 1
        self.x += dx * self.speed * dt
        self.x = max(self.W / 2, min(WIDTH - self.W / 2, self.x))
        self.cooldown = max(0.0, self.cooldown - dt)
        self.invulnerable = max(0.0, self.invulnerable - dt)

    def draw(self, surf, t):
        # blink while invulnerable
        if self.invulnerable > 0 and int(t * 12) % 2 == 0:
            return
        cx, cy = self.x, self.y
        # engine flame
        flame = 10 + 5 * math.sin(t * 40)
        pygame.draw.polygon(surf, ORANGE, [(cx - 8, cy + 20), (cx + 8, cy + 20), (cx, cy + 22 + flame)])
        pygame.draw.polygon(surf, YELLOW, [(cx - 4, cy + 20), (cx + 4, cy + 20), (cx, cy + 20 + flame * 0.6)])
        # wings
        pygame.draw.polygon(surf, (70, 110, 200), [(cx - 26, cy + 20), (cx - 8, cy - 4), (cx - 8, cy + 20)])
        pygame.draw.polygon(surf, (70, 110, 200), [(cx + 26, cy + 20), (cx + 8, cy - 4), (cx + 8, cy + 20)])
        # body
        pygame.draw.polygon(surf, (200, 210, 230), [(cx, cy - 26), (cx + 12, cy + 20), (cx - 12, cy + 20)])
        pygame.draw.polygon(surf, WHITE, [(cx, cy - 26), (cx + 5, cy + 20), (cx - 5, cy + 20)])
        # cockpit
        pygame.draw.circle(surf, CYAN, (int(cx), int(cy - 4)), 5)
        # missile pods
        pygame.draw.rect(surf, RED, (cx - 22, cy + 6, 4, 14))
        pygame.draw.rect(surf, RED, (cx + 18, cy + 6, 4, 14))


class Missile:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.speed = 700
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(self.x - 4, self.y - 14, 8, 28)

    def update(self, dt):
        self.y -= self.speed * dt
        if self.y < -30:
            self.alive = False

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        # exhaust trail
        pygame.draw.polygon(surf, ORANGE, [(x - 3, y + 12), (x + 3, y + 12), (x, y + 26 + random.randint(0, 6))])
        # body + nose
        pygame.draw.rect(surf, (220, 220, 230), (x - 3, y - 8, 6, 20))
        pygame.draw.polygon(surf, RED, [(x - 4, y - 8), (x + 4, y - 8), (x, y - 16)])
        pygame.draw.polygon(surf, RED, [(x - 3, y + 8), (x - 7, y + 14), (x - 3, y + 14)])
        pygame.draw.polygon(surf, RED, [(x + 3, y + 8), (x + 7, y + 14), (x + 3, y + 14)])


class Heart:
    def __init__(self):
        self.x = random.randint(60, WIDTH - 60)
        self.y = -30
        self.speed = 150
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(self.x - 18, self.y - 18, 36, 36)

    def update(self, dt):
        self.y += self.speed * dt
        if self.y > HEIGHT + 30:
            self.alive = False

    def draw(self, surf):
        x, y = int(self.x), int(self.y)
        pygame.draw.circle(surf, RED, (x - 7, y - 3), 8)
        pygame.draw.circle(surf, RED, (x + 7, y - 3), 8)
        pygame.draw.polygon(surf, RED, [(x - 15, y + 3), (x + 15, y + 3), (x, y + 20)])
        pygame.draw.circle(surf, PINK, (x - 9, y - 6), 3)


class Alien:
    SIZE = 46
    APPEAR_TIME = 0.6

    def __init__(self, level):
        self.x = random.randint(50, WIDTH - 50)
        self.y = random.randint(40, 260)  # appears at a random spot in upper area
        self.base_x = self.x
        self.color = random.choice(ALIEN_COLORS)
        self.age = 0.0
        self.phase = random.uniform(0, math.tau)
        self.sway = random.randint(20, 70)
        self.sway_speed = random.uniform(1.0, 2.2)
        self.speed = alien_speed(level) * random.uniform(0.8, 1.2)
        self.alive = True

    @property
    def visible_scale(self):
        return min(1.0, self.age / self.APPEAR_TIME)

    @property
    def solid(self):
        return self.age >= self.APPEAR_TIME

    @property
    def rect(self):
        s = self.SIZE
        return pygame.Rect(self.x - s / 2, self.y - s / 2, s, s)

    def update(self, dt):
        self.age += dt
        if self.solid:
            self.y += self.speed * dt
            self.x = self.base_x + math.sin(self.age * self.sway_speed + self.phase) * self.sway
            self.x = max(30, min(WIDTH - 30, self.x))

    def draw(self, surf):
        sc = self.visible_scale
        if sc < 1.0:
            # spawn-in effect: growing ring + shrinking-in saucer
            r = int(40 * (1 - sc) + 10)
            pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), r, 2)
        w = int(self.SIZE * sc)
        if w < 4:
            return
        h = int(w * 0.55)
        cx, cy = int(self.x), int(self.y)
        # dome
        pygame.draw.ellipse(surf, (160, 230, 255), (cx - w // 4, cy - h // 2 - h // 4, w // 2, h // 1.2))
        # saucer body
        pygame.draw.ellipse(surf, self.color, (cx - w // 2, cy - h // 4, w, h // 1.4))
        pygame.draw.ellipse(surf, WHITE, (cx - w // 2, cy - h // 4, w, h // 1.4), 2)
        # eyes
        pygame.draw.circle(surf, BLACK, (cx - w // 7, cy - h // 8), max(2, w // 12))
        pygame.draw.circle(surf, BLACK, (cx + w // 7, cy - h // 8), max(2, w // 12))
        # little legs
        for dx in (-w // 3, 0, w // 3):
            pygame.draw.line(surf, WHITE, (cx + dx, cy + h // 4), (cx + dx, cy + h // 2), 2)


class Particle:
    def __init__(self, x, y, color):
        a = random.uniform(0, math.tau)
        s = random.uniform(40, 260)
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * s, math.sin(a) * s
        self.life = random.uniform(0.35, 0.9)
        self.max_life = self.life
        self.color = color
        self.size = random.randint(2, 5)

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= 0.98
        self.vy *= 0.98
        self.life -= dt

    def draw(self, surf):
        f = max(0.0, self.life / self.max_life)
        c = (int(self.color[0] * f), int(self.color[1] * f), int(self.color[2] * f))
        pygame.draw.circle(surf, c, (int(self.x), int(self.y)), max(1, int(self.size * f)))


class Star:
    def __init__(self):
        self.x = random.randint(0, WIDTH)
        self.y = random.randint(0, HEIGHT)
        self.speed = random.uniform(15, 90)
        self.size = 1 if self.speed < 50 else 2

    def update(self, dt):
        self.y += self.speed * dt
        if self.y > HEIGHT:
            self.y = 0
            self.x = random.randint(0, WIDTH)

    def draw(self, surf):
        v = int(90 + self.speed * 1.5)
        pygame.draw.circle(surf, (v, v, v), (int(self.x), int(self.y)), self.size)


# ---------------------------------------------------------------- game
class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Alien Shooter")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas,couriernew,monospace", 24, bold=True)
        self.big = pygame.font.SysFont("consolas,couriernew,monospace", 64, bold=True)
        self.mid = pygame.font.SysFont("consolas,couriernew,monospace", 34, bold=True)
        self.stars = [Star() for _ in range(90)]
        self.time = 0.0
        self.state = "menu"  # menu, intro, playing, paused, gameover, win
        self.reset()

    # ---- setup
    def reset(self):
        self.level = 1
        self.score = 0
        self.lives = START_LIVES
        self.player = Player()
        self.start_level()

    def start_level(self):
        self.missiles = []
        self.aliens = []
        self.hearts = []
        self.particles = []
        self.pending_spawns = []  # countdown timers for aliens about to appear
        self.kills = 0
        self.intro_timer = 1.8
        self.shake = 0.0
        self.player.invulnerable = 1.0
        if self.level % 3 == 0:
            self.hearts.append(Heart())
        self.fill_spawns()
        if self.state != "menu":
            self.state = "intro"

    def fill_spawns(self):
        """Keep exactly ALIENS_ON_SCREEN aliens alive or about to appear."""
        while len(self.aliens) + len(self.pending_spawns) < ALIENS_ON_SCREEN:
            self.pending_spawns.append(random.uniform(0.1, 1.4))

    # ---- helpers
    def explode(self, x, y, color, n=26):
        for _ in range(n):
            self.particles.append(Particle(x, y, color))
        for _ in range(n // 3):
            self.particles.append(Particle(x, y, YELLOW))

    def lose_life(self):
        self.lives -= 1
        self.explode(self.player.x, self.player.y, RED, 40)
        self.shake = 0.4
        if self.lives <= 0:
            self.state = "gameover"
        else:
            self.player.invulnerable = 2.0

    def collect_heart(self):
        self.lives += 1
        self.score += 250
        self.explode(self.player.x, self.player.y - 20, PINK, 18)

    def fire(self):
        if self.player.cooldown <= 0:
            self.missiles.append(Missile(self.player.x, self.player.y - 28))
            self.player.cooldown = 0.28

    # ---- update
    def update(self, dt):
        for s in self.stars:
            s.update(dt)
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        self.shake = max(0.0, self.shake - dt)

        if self.state == "intro":
            self.intro_timer -= dt
            self.player.update(dt, pygame.key.get_pressed())
            if self.intro_timer <= 0:
                self.state = "playing"
            return

        if self.state != "playing":
            return

        keys = pygame.key.get_pressed()
        self.player.update(dt, keys)
        if keys[pygame.K_SPACE]:
            self.fire()

        # spawn aliens that are due to appear
        for i in range(len(self.pending_spawns) - 1, -1, -1):
            self.pending_spawns[i] -= dt
            if self.pending_spawns[i] <= 0:
                self.pending_spawns.pop(i)
                self.aliens.append(Alien(self.level))

        for m in self.missiles:
            m.update(dt)
        for heart in self.hearts:
            heart.update(dt)
        for a in self.aliens:
            a.update(dt)

        # missile vs heart
        for m in self.missiles:
            if not m.alive:
                continue
            for heart in self.hearts:
                if heart.alive and m.rect.colliderect(heart.rect):
                    m.alive = False
                    heart.alive = False
                    self.collect_heart()
                    break

        # missile vs alien
        for m in self.missiles:
            if not m.alive:
                continue
            for a in self.aliens:
                if a.alive and a.solid and m.rect.colliderect(a.rect):
                    m.alive = False
                    a.alive = False
                    self.explode(a.x, a.y, a.color)
                    self.score += 100 + self.level * 10
                    self.kills += 1
                    break

        # alien vs player / alien reaches the ground
        for a in self.aliens:
            if not a.alive:
                continue
            if a.solid and a.rect.colliderect(self.player.rect) and self.player.invulnerable <= 0:
                a.alive = False
                self.explode(a.x, a.y, a.color)
                self.lose_life()
                if self.state == "gameover":
                    return
            elif a.y > HEIGHT - 10:
                a.alive = False
                self.explode(a.x, HEIGHT - 10, a.color, 14)
                self.shake = 0.25
                self.lose_life()
                if self.state == "gameover":
                    return

        self.missiles = [m for m in self.missiles if m.alive]
        self.aliens = [a for a in self.aliens if a.alive]
        self.hearts = [heart for heart in self.hearts if heart.alive]

        # level complete?
        if self.kills >= kills_needed(self.level):
            self.score += 500
            if self.level >= MAX_LEVEL:
                self.state = "win"
            else:
                self.level += 1
                self.start_level()
                self.state = "intro"
            return

        self.fill_spawns()

    # ---- drawing
    def text(self, font, msg, color, center=None, topleft=None, topright=None):
        img = font.render(msg, True, color)
        r = img.get_rect()
        if center:
            r.center = center
        if topleft:
            r.topleft = topleft
        if topright:
            r.topright = topright
        self.screen.blit(img, r)

    def draw_heart(self, x, y, size=12, color=RED):
        pygame.draw.circle(self.screen, color, (x - size // 2, y), size // 2 + 1)
        pygame.draw.circle(self.screen, color, (x + size // 2, y), size // 2 + 1)
        pygame.draw.polygon(self.screen, color, [(x - size, y + 2), (x + size, y + 2), (x, y + size + 6)])

    def draw_hud(self):
        self.text(self.font, f"SCORE {self.score}", WHITE, topleft=(14, 10))
        self.text(self.font, f"LEVEL {self.level}/{MAX_LEVEL}", YELLOW, center=(WIDTH // 2, 24))
        for i in range(self.lives):
            self.draw_heart(WIDTH - 30 - i * 36, 24, 10, RED)
        # progress bar
        need = kills_needed(self.level)
        frac = min(1.0, self.kills / need)
        pygame.draw.rect(self.screen, (60, 60, 80), (WIDTH // 2 - 120, 44, 240, 8), border_radius=4)
        pygame.draw.rect(self.screen, GREEN, (WIDTH // 2 - 120, 44, int(240 * frac), 8), border_radius=4)
        self.text(self.font, f"{self.kills}/{need}", WHITE, center=(WIDTH // 2, 68))

    def draw(self):
        surf = self.screen
        surf.fill((6, 6, 22))
        for s in self.stars:
            s.draw(surf)

        if self.state == "menu":
            self.text(self.big, "ALIEN SHOOTER", GREEN, center=(WIDTH // 2, 200))
            self.text(self.mid, "Defend Earth. Survive 30 levels.", WHITE, center=(WIDTH // 2, 290))
            self.text(self.font, "LEFT/RIGHT or A/D : move", CYAN, center=(WIDTH // 2, 380))
            self.text(self.font, "SPACE : fire missiles", CYAN, center=(WIDTH // 2, 415))
            self.text(self.font, "P : pause     ESC : quit", CYAN, center=(WIDTH // 2, 450))
            if int(self.time * 2) % 2 == 0:
                self.text(self.mid, "Press ENTER to start", YELLOW, center=(WIDTH // 2, 560))
            self.player.draw(surf, self.time)
            pygame.display.flip()
            return

        # world (with screen shake)
        world = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        for a in self.aliens:
            a.draw(world)
        for m in self.missiles:
            m.draw(world)
        for heart in self.hearts:
            heart.draw(world)
        if self.state != "gameover":
            self.player.draw(world, self.time)
        for p in self.particles:
            p.draw(world)
        ox = oy = 0
        if self.shake > 0:
            ox = random.randint(-6, 6)
            oy = random.randint(-6, 6)
        surf.blit(world, (ox, oy))

        self.draw_hud()

        if self.state == "intro":
            self.text(self.big, f"LEVEL {self.level}", YELLOW, center=(WIDTH // 2, HEIGHT // 2 - 40))
            self.text(self.font, f"Destroy {kills_needed(self.level)} aliens", WHITE,
                      center=(WIDTH // 2, HEIGHT // 2 + 20))
        elif self.state == "paused":
            self.text(self.big, "PAUSED", WHITE, center=(WIDTH // 2, HEIGHT // 2))
        elif self.state == "gameover":
            self.text(self.big, "GAME OVER", RED, center=(WIDTH // 2, HEIGHT // 2 - 60))
            self.text(self.mid, f"Score: {self.score}   Level: {self.level}", WHITE,
                      center=(WIDTH // 2, HEIGHT // 2 + 10))
            self.text(self.font, "Press R to restart  |  ESC to quit", YELLOW,
                      center=(WIDTH // 2, HEIGHT // 2 + 70))
        elif self.state == "win":
            self.text(self.big, "YOU WIN!", GREEN, center=(WIDTH // 2, HEIGHT // 2 - 60))
            self.text(self.mid, "All 30 levels cleared - Earth is saved!", WHITE,
                      center=(WIDTH // 2, HEIGHT // 2 + 10))
            self.text(self.mid, f"Final score: {self.score}", YELLOW, center=(WIDTH // 2, HEIGHT // 2 + 60))
            self.text(self.font, "Press R to play again  |  ESC to quit", CYAN,
                      center=(WIDTH // 2, HEIGHT // 2 + 120))

        pygame.display.flip()

    # ---- main loop
    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.time += dt
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_ESCAPE:
                        pygame.quit()
                        sys.exit()
                    if self.state == "menu" and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        self.state = "intro"
                        self.reset()
                        self.state = "intro"
                    elif e.key == pygame.K_p and self.state in ("playing", "paused"):
                        self.state = "paused" if self.state == "playing" else "playing"
                    elif e.key == pygame.K_r and self.state in ("gameover", "win"):
                        self.state = "intro"
                        self.reset()
                        self.state = "intro"
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    Game().run()