from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import pygame


# ==================== 基本设置 ====================

TILE = 40
COLS, ROWS = 21, 15
HUD_HEIGHT = 60
WIDTH = COLS * TILE
HEIGHT = ROWS * TILE + HUD_HEIGHT
FPS = 60

PLAYER_SIZE = 24
ENEMY_SIZE = 24
PLAYER_SPEED = 190.0
INVINCIBLE_TIME = 1.5

Cell = tuple[int, int]
Color = tuple[int, int, int]

COLORS: dict[str, Color] = {
    "bg": (12, 16, 30),
    "floor1": (22, 30, 50),
    "floor2": (26, 34, 56),
    "wall": (55, 80, 135),
    "wall_edge": (85, 115, 180),
    "player": (95, 215, 130),
    "enemy": (225, 80, 80),
    "homework": (245, 205, 80),
    "exit": (110, 200, 255),
    "exit_closed": (70, 80, 100),
    "text": (235, 240, 250),
    "dim": (130, 140, 160),
    "accent": (120, 180, 255),
    "red": (230, 90, 90),
    "hud": (14, 20, 38),
}


# ==================== 关卡 ====================

@dataclass(frozen=True)
class Level:
    name: str
    seconds: float
    hp: int
    enemy_speed: float
    grid: tuple[str, ...]


LEVELS: tuple[Level, ...] = (
    Level(
        "第1关 · 熟悉操作", 60, 3, 90,
        (
            "#####################",
            "#P..................#",
            "#.##...#####...##...#",
            "#...................#",
            "#..H..#.....#.......#",
            "#.....#..T..#.......#",
            "#..##.#.....#.##....#",
            "#..#...#####...#....#",
            "#..#..H........#....#",
            "#..#..#####....#....#",
            "#.....#.....#..##...#",
            "#.....#..#..#.......#",
            "#.....#..#..#....H..#",
            "#...............E...#",
            "#####################",
        ),
    ),
    Level(
        "第2关 · 速度提升", 55, 3, 110,
        (
            "#####################",
            "#P..#....H....#..T..#",
            "#.#.#.###.###.#..#..#",
            "#.#.....#...#....#..#",
            "#.####..#.#.#.##.#..#",
            "#....#....#.#....#..#",
            "#.##.###..#.#.####..#",
            "#.#....H..#.#.......#",
            "#.#.##....#.####.##.#",
            "#.#.#.H...#....#....#",
            "#.#.#.####.##..#....#",
            "#...#....H..#.......#",
            "#.####.####.######..#",
            "#T....H.........E...#",
            "#####################",
        ),
    ),
    Level(
        "第3关 · 最终考验", 50, 3, 130,
        (
            "#####################",
            "#P.H.#..T..#.H......#",
            "#.#..#.###.#.#..##..#",
            "#..H.#.#...#.#...#..#",
            "####.#.#.###.###.##.#",
            "#....#...H.#....#...#",
            "#.#####.#####.###.#.#",
            "#.#...H..T..#.H..#..#",
            "#.#.####.####.####..#",
            "#.#.......#....#....#",
            "#.##.###.###.##.##..#",
            "#T.....#H..#....#...#",
            "#.####.###.####.##..#",
            "#..............E....#",
            "#####################",
        ),
    ),
)


MENU = "menu"
PLAYING = "playing"
PAUSED = "paused"
LEVEL_CLEAR = "level_clear"
GAME_OVER = "game_over"
VICTORY = "victory"


# ==================== BFS 寻路 ====================

def is_walkable(grid: tuple[str, ...], cell: Cell) -> bool:
    col, row = cell
    return (
        0 <= row < len(grid)
        and 0 <= col < len(grid[row])
        and grid[row][col] != "#"
    )


def bfs_next_step(
    grid: tuple[str, ...],
    start: Cell,
    goal: Cell,
) -> Cell | None:
    if not is_walkable(grid, start) or not is_walkable(grid, goal):
        return None

    if start == goal:
        return start

    queue: deque[Cell] = deque([start])
    parent: dict[Cell, Cell | None] = {start: None}
    directions: tuple[Cell, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))

    while queue:
        current = queue.popleft()

        if current == goal:
            break

        for dx, dy in directions:
            next_cell = (current[0] + dx, current[1] + dy)

            if next_cell not in parent and is_walkable(grid, next_cell):
                parent[next_cell] = current
                queue.append(next_cell)

    if goal not in parent:
        return None

    current = goal

    while parent[current] != start:
        previous = parent[current]

        if previous is None:
            return None

        current = previous

    return current


# ==================== 秽物体 ====================

class MovingObject:
    def __init__(self, x: float, y: float, size: int) -> None:
        self.position = pygame.Vector2(x, y)
        self.rect = pygame.Rect(round(x), round(y), size, size)

    def move(self, dx: float, dy: float, walls: list[pygame.Rect]) -> None:
        self.position.x += dx
        self.rect.x = round(self.position.x)

        for wall in walls:
            if self.rect.colliderect(wall):
                if dx > 0:
                    self.rect.right = wall.left
                elif dx < 0:
                    self.rect.left = wall.right

                self.position.x = self.rect.x

        self.position.y += dy
        self.rect.y = round(self.position.y)

        for wall in walls:
            if self.rect.colliderect(wall):
                if dy > 0:
                    self.rect.bottom = wall.top
                elif dy < 0:
                    self.rect.top = wall.bottom

                self.position.y = self.rect.y


# ==================== 游戏主体 ====================

class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("校园逃生")

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()

        self.fonts: dict[int, pygame.font.Font] = {
            size: pygame.font.SysFont(
                ["Microsoft YaHei", "SimHei", "Arial"],
                size,
            )
            for size in (14, 16, 18, 22, 24, 48)
        }

        self.running = True
        self.state = MENU

        self.level_index = 0
        self.level_name = ""
        self.score = 0

        self.grid: tuple[str, ...] = ()
        self.walls: list[pygame.Rect] = []
        self.homeworks: list[pygame.Rect] = []
        self.enemies: list[MovingObject] = []

        self.player: MovingObject | None = None
        self.exit_rect: pygame.Rect | None = None

        self.collected = 0
        self.total_homeworks = 0
        self.time_left = 0.0

        self.hp = 3
        self.total_hp = 3
        self.enemy_speed = 90.0
        self.invincible_left = 0.0

    def load_level(self, index: int) -> None:
        level = LEVELS[index]

        self.grid = level.grid
        self.level_name = level.name
        self.time_left = level.seconds
        self.enemy_speed = level.enemy_speed
        self.hp = self.total_hp = level.hp

        self.walls.clear()
        self.homeworks.clear()
        self.enemies.clear()

        self.player = None
        self.exit_rect = None

        for row, line in enumerate(self.grid):
            for col, symbol in enumerate(line):
                x = col * TILE
                y = row * TILE + HUD_HEIGHT

                if symbol == "#":
                    self.walls.append(pygame.Rect(x, y, TILE, TILE))

                elif symbol == "P":
                    offset = (TILE - PLAYER_SIZE) / 2
                    self.player = MovingObject(
                        x + offset,
                        y + offset,
                        PLAYER_SIZE,
                    )

                elif symbol == "T":
                    offset = (TILE - ENEMY_SIZE) / 2
                    self.enemies.append(
                        MovingObject(
                            x + offset,
                            y + offset,
                            ENEMY_SIZE,
                        )
                    )

                elif symbol == "H":
                    self.homeworks.append(
                        pygame.Rect(x + 10, y + 10, TILE - 20, TILE - 20)
                    )

                elif symbol == "E":
                    self.exit_rect = pygame.Rect(
                        x + 5,
                        y + 5,
                        TILE - 10,
                        TILE - 10,
                    )

        if self.player is None or self.exit_rect is None:
            raise ValueError("地图必须包含玩家 P 和出口 E")

        self.collected = 0
        self.total_homeworks = len(self.homeworks)
        self.invincible_left = 0.0
        self.state = PLAYING

    @staticmethod
    def get_cell(obj: MovingObject) -> Cell:
        center_x, center_y = obj.rect.center
        return center_x // TILE, (center_y - HUD_HEIGHT) // TILE

    def handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False

                elif event.key == pygame.K_p:
                    if self.state == PLAYING:
                        self.state = PAUSED
                    elif self.state == PAUSED:
                        self.state = PLAYING

                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.state == MENU:
                        self.score = 0
                        self.level_index = 0
                        self.load_level(0)

                    elif self.state == LEVEL_CLEAR:
                        self.level_index += 1
                        self.load_level(self.level_index)

                    elif self.state in (GAME_OVER, VICTORY):
                        self.state = MENU

    def update_player(self, dt: float) -> None:
        player = self.player

        if player is None:
            return

        keys = pygame.key.get_pressed()

        horizontal = int(
            keys[pygame.K_RIGHT] or keys[pygame.K_d]
        ) - int(
            keys[pygame.K_LEFT] or keys[pygame.K_a]
        )

        vertical = int(
            keys[pygame.K_DOWN] or keys[pygame.K_s]
        ) - int(
            keys[pygame.K_UP] or keys[pygame.K_w]
        )

        direction = pygame.Vector2(horizontal, vertical)

        if direction.length_squared() > 0:
            direction = direction.normalize()

            player.move(
                direction.x * PLAYER_SPEED * dt,
                direction.y * PLAYER_SPEED * dt,
                self.walls,
            )

    def update_enemies(self, dt: float) -> None:
        player = self.player

        if player is None:
            return

        player_cell = self.get_cell(player)
        move_distance = self.enemy_speed * dt

        def approach(difference: float) -> float:
            if abs(difference) <= move_distance:
                return difference

            return move_distance if difference > 0 else -move_distance

        for enemy in self.enemies:
            enemy_cell = self.get_cell(enemy)

            next_cell = bfs_next_step(
                self.grid,
                enemy_cell,
                player_cell,
            )

            if next_cell is not None:
                if next_cell == enemy_cell:
                    difference = (
                        pygame.Vector2(player.rect.center)
                        - pygame.Vector2(enemy.rect.center)
                    )

                    if difference.length_squared() > 1:
                        direction = difference.normalize()

                        enemy.move(
                            direction.x * move_distance,
                            direction.y * move_distance,
                            self.walls,
                        )

                else:
                    target_x = (
                        next_cell[0] * TILE
                        + (TILE - enemy.rect.width) / 2
                    )

                    target_y = (
                        next_cell[1] * TILE
                        + HUD_HEIGHT
                        + (TILE - enemy.rect.height) / 2
                    )

                    # 横向行走前，先对齐纵向中心
                    if next_cell[0] != enemy_cell[0]:
                        y_difference = target_y - enemy.position.y

                        if abs(y_difference) > 0.5:
                            enemy.move(
                                0,
                                approach(y_difference),
                                self.walls,
                            )
                        else:
                            enemy.position.y = target_y
                            enemy.rect.y = round(target_y)

                            enemy.move(
                                approach(target_x - enemy.position.x),
                                0,
                                self.walls,
                            )

                    # 纵向行走前，先对齐横向中心
                    else:
                        x_difference = target_x - enemy.position.x

                        if abs(x_difference) > 0.5:
                            enemy.move(
                                approach(x_difference),
                                0,
                                self.walls,
                            )
                        else:
                            enemy.position.x = target_x
                            enemy.rect.x = round(target_x)

                            enemy.move(
                                0,
                                approach(target_y - enemy.position.y),
                                self.walls,
                            )

            if (
                self.invincible_left <= 0
                and enemy.rect.colliderect(player.rect)
            ):
                self.hp -= 1
                self.invincible_left = INVINCIBLE_TIME

                if self.hp <= 0:
                    self.state = GAME_OVER
                    return

    def update(self, dt: float) -> None:
        if self.state != PLAYING:
            return

        player = self.player
        exit_rect = self.exit_rect

        if player is None or exit_rect is None:
            return

        self.time_left = max(0.0, self.time_left - dt)
        self.invincible_left = max(0.0, self.invincible_left - dt)

        if self.time_left <= 0:
            self.state = GAME_OVER
            return

        self.update_player(dt)

        for homework in self.homeworks[:]:
            if player.rect.colliderect(homework):
                self.homeworks.remove(homework)
                self.collected += 1
                self.score += 10

        if (
            self.collected == self.total_homeworks
            and player.rect.colliderect(exit_rect)
        ):
            self.score += int(self.time_left) * 5

            if self.level_index + 1 < len(LEVELS):
                self.state = LEVEL_CLEAR
            else:
                self.state = VICTORY

            return

        self.update_enemies(dt)

    def draw_text(
        self,
        text: str,
        position: tuple[int, int],
        color: Color,
        size: int = 18,
        center: bool = True,
    ) -> None:
        surface = self.fonts[size].render(text, True, color)
        rect = surface.get_rect()

        if center:
            rect.center = position
        else:
            rect.topleft = position

        self.screen.blit(surface, rect)

    def draw_world(self) -> None:
        self.screen.fill(COLORS["bg"])

        for row in range(ROWS):
            for col in range(COLS):
                color = (
                    COLORS["floor1"]
                    if (row + col) % 2 == 0
                    else COLORS["floor2"]
                )

                pygame.draw.rect(
                    self.screen,
                    color,
                    (
                        col * TILE,
                        row * TILE + HUD_HEIGHT,
                        TILE,
                        TILE,
                    ),
                )

        for wall in self.walls:
            pygame.draw.rect(self.screen, COLORS["wall"], wall)
            pygame.draw.rect(self.screen, COLORS["wall_edge"], wall, 2)

        if self.exit_rect is not None:
            exit_open = self.collected == self.total_homeworks
            exit_color = (
                COLORS["exit"]
                if exit_open
                else COLORS["exit_closed"]
            )

            pygame.draw.rect(
                self.screen,
                exit_color,
                self.exit_rect,
                border_radius=6,
            )

            if exit_open:
                self.draw_text(
                    "出口",
                    self.exit_rect.center,
                    (10, 30, 60),
                    14,
                )

        for homework in self.homeworks:
            pygame.draw.rect(
                self.screen,
                COLORS["homework"],
                homework,
                border_radius=4,
            )

            pygame.draw.line(
                self.screen,
                (120, 90, 20),
                (homework.left + 4, homework.centery),
                (homework.right - 4, homework.centery),
                2,
            )

        for enemy in self.enemies:
            pygame.draw.rect(
                self.screen,
                COLORS["enemy"],
                enemy.rect,
                border_radius=6,
            )

            pygame.draw.circle(
                self.screen,
                (50, 0, 0),
                (enemy.rect.centerx - 5, enemy.rect.centery - 4),
                3,
            )

            pygame.draw.circle(
                self.screen,
                (50, 0, 0),
                (enemy.rect.centerx + 5, enemy.rect.centery - 4),
                3,
            )

        player = self.player

        if player is not None:
            visible = (
                self.invincible_left <= 0
                or int(self.invincible_left * 10) % 2 == 0
            )

            if visible:
                pygame.draw.rect(
                    self.screen,
                    COLORS["player"],
                    player.rect,
                    border_radius=6,
                )

                pygame.draw.circle(
                    self.screen,
                    (10, 40, 20),
                    (player.rect.centerx - 5, player.rect.centery - 3),
                    2,
                )

                pygame.draw.circle(
                    self.screen,
                    (10, 40, 20),
                    (player.rect.centerx + 5, player.rect.centery - 3),
                    2,
                )

    def draw_hud(self) -> None:
        pygame.draw.rect(
            self.screen,
            COLORS["hud"],
            (0, 0, WIDTH, HUD_HEIGHT),
        )

        pygame.draw.line(
            self.screen,
            COLORS["wall_edge"],
            (0, HUD_HEIGHT),
            (WIDTH, HUD_HEIGHT),
            2,
        )

        for index in range(self.total_hp):
            color = (
                COLORS["red"]
                if index < self.hp
                else (60, 60, 70)
            )

            pygame.draw.circle(
                self.screen,
                color,
                (35 + index * 26, 30),
                10,
            )

        time_color = (
            COLORS["text"]
            if self.time_left > 10
            else COLORS["red"]
        )

        self.draw_text(
            f"时间 {int(self.time_left):02d}s",
            (WIDTH // 2, 27),
            time_color,
            22,
        )

        self.draw_text(
            f"作业 {self.collected}/{self.total_homeworks}",
            (WIDTH - 110, 22),
            COLORS["homework"],
            18,
        )

        self.draw_text(
            f"分数 {self.score}",
            (WIDTH - 70, 47),
            COLORS["dim"],
            14,
        )

        self.draw_text(
            self.level_name,
            (15, 42),
            COLORS["dim"],
            14,
            center=False,
        )

    def draw_overlay(self) -> None:
        if self.state == PLAYING:
            return

        shade = pygame.Surface(
            (WIDTH, HEIGHT),
            pygame.SRCALPHA,
        )

        shade.fill((0, 0, 0, 200))
        self.screen.blit(shade, (0, 0))

        center_x = WIDTH // 2
        center_y = HEIGHT // 2

        if self.state == MENU:
            self.draw_text(
                "校园逃生",
                (center_x, 150),
                COLORS["text"],
                48,
            )

            self.draw_text(
                "收集全部作业，然后到达出口",
                (center_x, 220),
                COLORS["dim"],
                22,
            )

            self.draw_text(
                "WASD/方向键移动  P暂停  Esc退出",
                (center_x, 265),
                COLORS["dim"],
                16,
            )

            self.draw_text(
                "按 Enter 开始游戏",
                (center_x, 325),
                COLORS["accent"],
                24,
            )

        elif self.state == PAUSED:
            self.draw_text(
                "已暂停",
                (center_x, center_y - 30),
                COLORS["text"],
                48,
            )

            self.draw_text(
                "按 P 继续",
                (center_x, center_y + 35),
                COLORS["dim"],
                18,
            )

        elif self.state == LEVEL_CLEAR:
            self.draw_text(
                "关卡通过！",
                (center_x, center_y - 55),
                COLORS["player"],
                48,
            )

            self.draw_text(
                f"当前分数：{self.score}",
                (center_x, center_y + 10),
                COLORS["text"],
                24,
            )

            self.draw_text(
                "按 Enter 进入下一关",
                (center_x, center_y + 65),
                COLORS["accent"],
                18,
            )

        elif self.state == GAME_OVER:
            self.draw_text(
                "游戏结束",
                (center_x, center_y - 55),
                COLORS["red"],
                48,
            )

            self.draw_text(
                f"分数：{self.score}",
                (center_x, center_y + 10),
                COLORS["text"],
                24,
            )

            self.draw_text(
                "按 Enter 返回主菜单",
                (center_x, center_y + 60),
                COLORS["accent"],
                18,
            )

        elif self.state == VICTORY:
            self.draw_text(
                "恭喜全部通关！",
                (center_x, center_y - 70),
                COLORS["homework"],
                48,
            )

            self.draw_text(
                f"最终分数：{self.score}",
                (center_x, center_y),
                COLORS["text"],
                24,
            )

            self.draw_text(
                "按 Enter 返回主菜单",
                (center_x, center_y + 65),
                COLORS["accent"],
                18,
            )

    def draw(self) -> None:
        self.draw_world()
        self.draw_hud()
        self.draw_overlay()
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(
                self.clock.tick(FPS) / 1000.0,
                0.05,
            )

            self.handle_events()
            self.update(dt)
            self.draw()

        pygame.quit()


if __name__ == "__main__":
    Game().run()