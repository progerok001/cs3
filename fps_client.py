import pygame
import socket
import threading
import math
import sys
import time

# Инициализация Pygame
pygame.init()

# Константы
WIDTH, HEIGHT = 800, 600
FPS = 60

# Цвета
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
GRAY = (100, 100, 100)
DARK_GRAY = (50, 50, 50)
YELLOW = (255, 255, 0)

# Создание окна
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("2.5D FPS Shooter - Клиент")
clock = pygame.time.Clock()
font = pygame.font.SysFont('Arial', 24)
small_font = pygame.font.SysFont('Arial', 18)

class Player:
    def __init__(self, x, y, angle, player_id, color, is_me=False):
        self.x = x
        self.y = y
        self.angle = angle
        self.player_id = player_id
        self.color = color
        self.health = 100
        self.is_me = is_me
        self.alive = True
        self.kills = 0
        self.deaths = 0
        self.radius = 15

    def draw(self, screen, camera_x, camera_y):
        if not self.health>0:
            return
            
        # Рисуем игрока
        screen_x = self.x - camera_x
        screen_y = self.y - camera_y
        
        pygame.draw.circle(screen, self.color, (int(screen_x), int(screen_y)), self.radius)
        
        # Линия направления взгляда
        end_x = screen_x + math.cos(self.angle) * 20
        end_y = screen_y + math.sin(self.angle) * 20
        pygame.draw.line(screen, WHITE, (screen_x, screen_y), (end_x, end_y), 2)
        
        # Полоска здоровья
        health_width = 30
        health_height = 5
        health_x = screen_x - health_width // 2
        health_y = screen_y - self.radius - 10
        
        pygame.draw.rect(screen, RED, (health_x, health_y, health_width, health_height))
        pygame.draw.rect(screen, GREEN, (health_x, health_y, health_width * (self.health / 100), health_height))

class Bullet:
    def __init__(self, x, y, angle, player_id):
        self.x = x
        self.y = y
        self.angle = angle
        self.player_id = player_id
        self.radius = 3

    def draw(self, screen, camera_x, camera_y):
        pygame.draw.circle(screen, YELLOW, 
                          (int(self.x - camera_x), int(self.y - camera_y)), 
                          self.radius)

class Wall:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)

    def draw(self, screen, camera_x, camera_y):
        pygame.draw.rect(screen, GRAY, 
                        (self.rect.x - camera_x, self.rect.y - camera_y, 
                         self.rect.width, self.rect.height))

class InputBox:
    def __init__(self, x, y, width, height, text=''):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = (70, 70, 100)
        self.text = text
        self.active = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.color = (100, 100, 130) if self.active else (70, 70, 100)
            
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            else:
                self.text += event.unicode
        return self.active

    def draw(self, screen):
        pygame.draw.rect(screen, self.color, self.rect, border_radius=3)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=3)
        text_surface = small_font.render(self.text, True, WHITE)
        screen.blit(text_surface, (self.rect.x + 5, self.rect.y + (self.rect.height - text_surface.get_height()) // 2))

class Button:
    def __init__(self, x, y, width, height, text, action=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.hovered = False

    def draw(self, screen):
        color = (90, 90, 120) if self.hovered else (70, 70, 100)
        pygame.draw.rect(screen, color, self.rect, border_radius=5)
        pygame.draw.rect(screen, WHITE, self.rect, 2, border_radius=5)
        
        text_surface = font.render(self.text, True, WHITE)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.hovered and self.action:
                return self.action()
        return False

class FPSClient:
    def __init__(self):
        self.running = True
        self.connected = False
        self.game_started = False
        self.connecting = False
        
        # Сетевые переменные
        self.socket = None
        self.server_ip = "localhost"
        self.server_port = 53000
        
        # Игровые объекты
        self.map_data = []
        self.walls = []
        self.players = {}
        self.bullets = []
        self.my_player_id = None
        
        # Камера
        self.camera_x = 0
        self.camera_y = 0
        
        # Ввод
        self.ip_input = InputBox(WIDTH//2 - 100, 200, 200, 40, "localhost")
        self.port_input = InputBox(WIDTH//2 - 100, 270, 200, 40, "53000")
        self.active_input = "ip"
        
        # Элементы UI
        self.setup_ui()
        
        # Сетевой поток
        self.network_thread = None

    def setup_ui(self):
        # Кнопки главного меню
        button_width, button_height = 200, 50
        center_x = WIDTH // 2 - button_width // 2
        
        self.connect_button = Button(center_x, 200, button_width, button_height, "Подключиться", self.connect_to_server)
        self.quit_button = Button(center_x, 270, button_width, button_height, "Выход", self.quit_game)
        
        # Кнопка назад
        self.back_button = Button(center_x, 400, button_width, button_height, "Назад", self.back_to_menu)

    def connect_to_server(self):
        self.connecting = True
        return True

    def back_to_menu(self):
        self.connecting = False
        if self.connected:
            self.disconnect()
        return True

    def quit_game(self):
        self.running = False
        if self.connected:
            self.disconnect()
        return True

    def disconnect(self):
        self.connected = False
        self.game_started = False
        if self.socket:
            self.socket.close()
        if self.network_thread:
            self.network_thread.join(timeout=1.0)

    def create_walls(self):
        self.walls = []
        for y in range(len(self.map_data)):
            for x in range(len(self.map_data[0])):
                if self.map_data[y][x] == 1:
                    self.walls.append(Wall(x * 50, y * 50, 50, 50))

    def draw_game(self):
        screen.fill(BLACK)
        
        # Отрисовка стен
        for wall in self.walls:
            wall.draw(screen, self.camera_x, self.camera_y)
        
        # Отрисовка пуль
        for bullet in self.bullets:
            bullet.draw(screen, self.camera_x, self.camera_y)
        
        # Отрисовка игроков
        for player in self.players.values():
            player.draw(screen, self.camera_x, self.camera_y)
        
        # Интерфейс
        self.draw_ui()

    def draw_ui(self):
        # Статистика
        if self.my_player_id and self.my_player_id in self.players:
            my_player = self.players[self.my_player_id]
            
            # Здоровье
            health_text = f"Здоровье: {my_player.health}"
            health_color = WHITE if my_player.health > 50 else RED
            health_surface = font.render(health_text, True, health_color)
            screen.blit(health_surface, (10, 10))
            
            # Статистика убийств/смертей
            stats_text = f"Убийств: {my_player.kills} | Смертей: {my_player.deaths}"
            stats_surface = font.render(stats_text, True, WHITE)
            screen.blit(stats_surface, (10, 40))
            
            # Сообщение о смерти
            if not my_player.health>0:
                respawn_text = "ВЫ УМЕРЛИ! Возрождение через 3 секунды..."
                respawn_surface = font.render(respawn_text, True, RED)
                screen.blit(respawn_surface, (WIDTH//2 - respawn_surface.get_width()//2, HEIGHT//2 - 50))
        
        # Количество игроков
        players_text = f"Игроков онлайн: {len(self.players)}"
        players_surface = font.render(players_text, True, WHITE)
        screen.blit(players_surface, (WIDTH - players_surface.get_width() - 10, 10))
        
        # Управление
        controls = [
            "WASD - движение",
            "Мышь - прицеливание", 
            "ЛКМ - стрельба",
            "ESC - выход в меню"
        ]
        
        for i, control in enumerate(controls):
            control_surface = small_font.render(control, True, WHITE)
            screen.blit(control_surface, (WIDTH - control_surface.get_width() - 10, 40 + i * 20))

    def draw_main_menu(self):
        screen.fill(DARK_GRAY)
        
        title_font = pygame.font.SysFont('Arial', 48)
        title_surface = title_font.render("2.5D FPS Shooter", True, WHITE)
        screen.blit(title_surface, (WIDTH//2 - title_surface.get_width()//2, 100))
        
        self.connect_button.draw(screen)
        self.quit_button.draw(screen)

    def draw_connect_screen(self):
        screen.fill(DARK_GRAY)
        
        title = font.render("Подключение к серверу", True, WHITE)
        screen.blit(title, (WIDTH//2 - title.get_width()//2, 100))
        
        # Поля ввода
        ip_label = small_font.render("IP сервера:", True, WHITE)
        port_label = small_font.render("Порт:", True, WHITE)
        
        screen.blit(ip_label, (WIDTH//2 - 150, 180))
        screen.blit(port_label, (WIDTH//2 - 150, 250))
        
        self.ip_input.draw(screen)
        self.port_input.draw(screen)
        
        # Инструкция
        instruct_text = "TAB - переключение, ENTER - подключение"
        instruct_surface = small_font.render(instruct_text, True, WHITE)
        screen.blit(instruct_surface, (WIDTH//2 - instruct_surface.get_width()//2, 320))
        
        self.back_button.draw(screen)

    def update_camera(self):
        if self.my_player_id and self.my_player_id in self.players:
            my_player = self.players[self.my_player_id]
            self.camera_x = my_player.x - WIDTH // 2
            self.camera_y = my_player.y - HEIGHT // 2

    def connect(self):
        try:
            self.server_ip = self.ip_input.text
            self.server_port = int(self.port_input.text)
            
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.server_ip, self.server_port))
            self.connected = True
            self.connecting = False
            
            # Запускаем поток для получения данных
            self.network_thread = threading.Thread(target=self.receive_data)
            self.network_thread.daemon = True
            self.network_thread.start()
            
            return True
        except Exception as e:
            print(f"Ошибка подключения: {e}")
            return False

    def receive_data(self):
        while self.connected and self.running:
            try:
                self.socket.settimeout(1.0)
                data = self.socket.recv(4096).decode('utf-8')
                if not data:
                    break
                
                self.process_server_data(data)
                
            except Exception as e:
                print(f"Ошибка получения данных: {e}")
                break
        
        self.connected = False
        self.game_started = False

    def process_server_data(self, data):
        messages = data.split('|')
        for message in messages:
            if not message:
                continue
                
            if message.startswith("MAP:"):
                # Получаем данные карты
                map_str = message[4:]
                rows = map_str.split(',')
                self.map_data = []
                for i in range(0, len(rows), 8):
                    if i + 8 <= len(rows):
                        self.map_data.append(list(map(int, rows[i:i+8])))
                self.create_walls()
                
            elif message.startswith("PLAYER_INIT:"):
                # Получаем ID и цвет игрока
                parts = message.split(":")
                self.my_player_id = int(parts[1])
                color = (int(parts[2]), int(parts[3]), int(parts[4]))
                self.game_started = True
                
            elif message.startswith("PLAYERS:"):
                # Обновляем данные игроков
                players_data = message[8:]
                player_entries = players_data.split(';')
                
                for entry in player_entries:
                    if not entry:
                        continue
                    
                    parts = entry.split(':')
                    if len(parts) >= 11:
                        player_id = int(parts[0])
                        x, y, angle, health = map(float, parts[1:5])
                        alive = bool(int(parts[5]))
                        kills = int(parts[6])
                        deaths = int(parts[7])
                        color = (int(parts[8]), int(parts[9]), int(parts[10]))
                        
                        if player_id not in self.players:
                            self.players[player_id] = Player(x, y, angle, player_id, color, player_id == self.my_player_id)
                        
                        self.players[player_id].x = x
                        self.players[player_id].y = y
                        self.players[player_id].angle = angle
                        self.players[player_id].health = health
                        self.players[player_id].alive = alive
                        self.players[player_id].kills = kills
                        self.players[player_id].deaths = deaths
                        if player_id == self.my_player_id:
                            self.players[player_id].is_me = True


                    
            elif message.startswith("BULLETS:"):
                # Обновляем пули
                bullets_data = message[8:]
                bullet_entries = bullets_data.split(';')
                self.bullets = []
                
                for entry in bullet_entries:
                    if not entry:
                        continue
                    
                    parts = entry.split(':')
                    if len(parts) >= 4:
                        x, y, angle = map(float, parts[0:3])
                        player_id = int(parts[3])
                        self.bullets.append(Bullet(x, y, angle, player_id))


    def send_player_update(self):
        if self.connected and self.my_player_id and self.my_player_id in self.players:
            my_player = self.players[self.my_player_id]
            try:
                # Формируем сообщение в правильном формате
                message = f"PLAYER_UPDATE:{my_player.x}:{my_player.y}:{my_player.angle}:{my_player.health}:{int(my_player.alive)}|"
                self.socket.send(message.encode('utf-8'))
            except Exception as e:
                print(f"Ошибка отправки обновления: {e}")
                self.connected = False

    def send_bullet(self, x, y, angle):
        if self.connected:
            try:
                message = f"BULLET:{x}:{y}:{angle}|"
                self.socket.send(message.encode('utf-8'))
            except Exception as e:
                print(f"Ошибка отправки пули: {e}")
                self.connected = False

    def run(self):
        last_update_time = 0
        update_interval = 1/30  # 30 обновлений в секунду
        
        while self.running:
            current_time = time.time()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        if self.game_started:
                            self.disconnect()
                        else:
                            self.running = False
                    elif event.key == pygame.K_RETURN and self.connecting:
                        self.connect()
                    elif event.key == pygame.K_TAB and self.connecting:
                        # Переключение между полями ввода
                        if self.active_input == "ip":
                            self.active_input = "port"
                            self.ip_input.active = False
                            self.port_input.active = True
                        else:
                            self.active_input = "ip"
                            self.ip_input.active = True
                            self.port_input.active = False
                
                elif event.type == pygame.MOUSEBUTTONDOWN and self.game_started:
                    if event.button == 1 and self.my_player_id and self.my_player_id in self.players:
                        my_player = self.players[self.my_player_id]
                        if my_player.health>0:
                            self.send_bullet(my_player.x, my_player.y, my_player.angle)
                
                # Обработка UI событий
                if not self.game_started:
                    if self.connecting:
                        self.ip_input.handle_event(event)
                        self.port_input.handle_event(event)
                        self.back_button.handle_event(event)
                    else:
                        self.connect_button.handle_event(event)
                        self.quit_button.handle_event(event)
            
            # Игровая логика
            if self.game_started and self.my_player_id and self.my_player_id in self.players:
                my_player = self.players[self.my_player_id]
                
                if my_player.health>0:  # ТОЛЬКО ЕСЛИ ИГРОК ЖИВ
                    # Управление движением
                    keys = pygame.key.get_pressed()
                    move_x, move_y = 0, 0
                    move_speed = 3
                    
                    if keys[pygame.K_w]:
                        move_y -= move_speed
                    if keys[pygame.K_s]:
                        move_y += move_speed
                    if keys[pygame.K_a]:
                        move_x -= move_speed
                    if keys[pygame.K_d]:
                        move_x += move_speed
                    
                    # Проверка коллизий со стенами
                    new_x = my_player.x + move_x
                    new_y = my_player.y + move_y
                    
                    map_x, map_y = int(new_x / 50), int(new_y / 50)
                    if (0 <= map_x < len(self.map_data[0]) and 
                        0 <= map_y < len(self.map_data) and 
                        self.map_data[map_y][map_x] == 0):
                        my_player.x = new_x
                        my_player.y = new_y
                    
                    # Поворот к курсору мыши
                    mouse_x, mouse_y = pygame.mouse.get_pos()
                    world_mouse_x = mouse_x + self.camera_x
                    world_mouse_y = mouse_y + self.camera_y
                    
                    dx = world_mouse_x - my_player.x
                    dy = world_mouse_y - my_player.y
                    my_player.angle = math.atan2(dy, dx)
                
                # Отправка обновления состояния (даже если игрок мертв)
                if current_time - last_update_time > update_interval:
                    self.send_player_update()
                    last_update_time = current_time
            
            # Обновление камеры
            self.update_camera()
            
            # Отрисовка
            if self.game_started:
                self.draw_game()
            elif self.connecting:
                self.draw_connect_screen()
            else:
                self.draw_main_menu()
            
            pygame.display.flip()
            clock.tick(FPS)
        
        self.disconnect()
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    client = FPSClient()
    client.run()