import socket
import threading
import time
import random
import math
import select
import pygame
import sys

class MapEditor:
    def __init__(self, width=8, height=8):
        pygame.init()
        self.cell_size = 60
        self.width = width
        self.height = height
        self.screen_width = self.width * self.cell_size + 200
        self.screen_height = self.height * self.cell_size + 100
        self.screen = pygame.display.set_mode((self.screen_width, self.screen_height))
        pygame.display.set_caption("Редактор карты сервера")
        
        self.map_data = [[0 for _ in range(width)] for _ in range(height)]
        self.selected_tool = 1  # 1 - стена, 0 - пустота
        self.dragging = False
        self.running = True
        
        # Цвета
        self.WHITE = (255, 255, 255)
        self.BLACK = (0, 0, 0)
        self.GRAY = (100, 100, 100)
        self.RED = (255, 0, 0)
        self.GREEN = (0, 255, 0)
        self.BLUE = (0, 0, 255)
        
        # Шрифты
        self.font = pygame.font.SysFont('Arial', 24)
        self.small_font = pygame.font.SysFont('Arial', 18)
        
    def draw_grid(self):
        # Рисуем сетку
        for x in range(self.width + 1):
            pygame.draw.line(self.screen, self.GRAY, 
                           (x * self.cell_size, 0), 
                           (x * self.cell_size, self.height * self.cell_size), 2)
        for y in range(self.height + 1):
            pygame.draw.line(self.screen, self.GRAY, 
                           (0, y * self.cell_size), 
                           (self.width * self.cell_size, y * self.cell_size), 2)
    
    def draw_cells(self):
        # Рисуем клетки
        for y in range(self.height):
            for x in range(self.width):
                rect = pygame.Rect(x * self.cell_size, y * self.cell_size, 
                                 self.cell_size, self.cell_size)
                if self.map_data[y][x] == 1:
                    pygame.draw.rect(self.screen, self.GRAY, rect)
                    pygame.draw.rect(self.screen, self.BLACK, rect, 2)
                else:
                    pygame.draw.rect(self.screen, self.WHITE, rect)
                    pygame.draw.rect(self.screen, self.BLACK, rect, 1)
    
    def draw_ui(self):
        # Панель инструментов
        panel_rect = pygame.Rect(self.width * self.cell_size + 10, 10, 180, self.screen_height - 20)
        pygame.draw.rect(self.screen, (200, 200, 200), panel_rect)
        pygame.draw.rect(self.screen, self.BLACK, panel_rect, 2)
        
        # Заголовок
        title = self.font.render("Редактор карты", True, self.BLACK)
        self.screen.blit(title, (panel_rect.x + 10, panel_rect.y + 10))
        
        # Инструменты
        tools_y = panel_rect.y + 50
        tools_text = self.small_font.render("Инструменты:", True, self.BLACK)
        self.screen.blit(tools_text, (panel_rect.x + 10, tools_y))
        
        # Кнопка стены
        wall_rect = pygame.Rect(panel_rect.x + 20, tools_y + 30, 140, 40)
        wall_color = self.GREEN if self.selected_tool == 1 else self.WHITE
        pygame.draw.rect(self.screen, wall_color, wall_rect)
        pygame.draw.rect(self.screen, self.BLACK, wall_rect, 2)
        wall_text = self.small_font.render("Стена", True, self.BLACK)
        self.screen.blit(wall_text, (wall_rect.x + 50, wall_rect.y + 12))
        
        # Кнопка пустоты
        empty_rect = pygame.Rect(panel_rect.x + 20, tools_y + 80, 140, 40)
        empty_color = self.GREEN if self.selected_tool == 0 else self.WHITE
        pygame.draw.rect(self.screen, empty_color, empty_rect)
        pygame.draw.rect(self.screen, self.BLACK, empty_rect, 2)
        empty_text = self.small_font.render("Пустота", True, self.BLACK)
        self.screen.blit(empty_text, (empty_rect.x + 45, empty_rect.y + 12))
        
        # Кнопка очистки
        clear_rect = pygame.Rect(panel_rect.x + 20, tools_y + 130, 140, 40)
        pygame.draw.rect(self.screen, self.RED, clear_rect)
        pygame.draw.rect(self.screen, self.BLACK, clear_rect, 2)
        clear_text = self.small_font.render("Очистить всё", True, self.WHITE)
        self.screen.blit(clear_text, (clear_rect.x + 25, clear_rect.y + 12))
        
        # Кнопка запуска сервера
        start_rect = pygame.Rect(panel_rect.x + 20, tools_y + 180, 140, 50)
        pygame.draw.rect(self.screen, self.GREEN, start_rect)
        pygame.draw.rect(self.screen, self.BLACK, start_rect, 2)
        start_text = self.small_font.render("Запустить сервер", True, self.WHITE)
        self.screen.blit(start_text, (start_rect.x + 15, start_rect.y + 15))
        
        # Информация
        info_y = tools_y + 250
        info_text = [
            "ЛКМ - рисовать",
            "ПКМ - стирать",
            "Размер: {}x{}".format(self.width, self.height),
            "Стен: {}".format(sum(row.count(1) for row in self.map_data))
        ]
        
        for i, text in enumerate(info_text):
            info_surface = self.small_font.render(text, True, self.BLACK)
            self.screen.blit(info_surface, (panel_rect.x + 10, info_y + i * 25))
        
        return wall_rect, empty_rect, clear_rect, start_rect
    
    def handle_click(self, pos):
        x, y = pos
        if x < self.width * self.cell_size and y < self.height * self.cell_size:
            # Клик по сетке
            cell_x = x // self.cell_size
            cell_y = y // self.cell_size
            if 0 <= cell_x < self.width and 0 <= cell_y < self.height:
                self.map_data[cell_y][cell_x] = self.selected_tool
    
    def handle_drag(self, pos):
        x, y = pos
        if x < self.width * self.cell_size and y < self.height * self.cell_size:
            cell_x = x // self.cell_size
            cell_y = y // self.cell_size
            if 0 <= cell_x < self.width and 0 <= cell_y < self.height:
                self.map_data[cell_y][cell_x] = self.selected_tool
    
    def clear_map(self):
        self.map_data = [[0 for _ in range(self.width)] for _ in range(self.height)]
    
    def run(self):
        while self.running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    return None
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # ЛКМ
                        pos = pygame.mouse.get_pos()
                        wall_rect, empty_rect, clear_rect, start_rect = self.draw_ui()
                        
                        # Проверка кликов по UI
                        if wall_rect.collidepoint(pos):
                            self.selected_tool = 1
                        elif empty_rect.collidepoint(pos):
                            self.selected_tool = 0
                        elif clear_rect.collidepoint(pos):
                            self.clear_map()
                        elif start_rect.collidepoint(pos):
                            return self.map_data  # Возвращаем карту для сервера
                        else:
                            self.handle_click(pos)
                            self.dragging = True
                    
                    elif event.button == 3:  # ПКМ
                        self.selected_tool = 0
                        self.handle_click(pygame.mouse.get_pos())
                        self.dragging = True
                
                elif event.type == pygame.MOUSEBUTTONUP:
                    if event.button in (1, 3):
                        self.dragging = False
                
                elif event.type == pygame.MOUSEMOTION:
                    if self.dragging:
                        self.handle_drag(pygame.mouse.get_pos())
            
            # Отрисовка
            self.screen.fill(self.WHITE)
            self.draw_cells()
            self.draw_grid()
            self.draw_ui()
            
            pygame.display.flip()
        
        return None

def get_map_from_editor():
    # Сначала запросим размер карты
    pygame.init()
    screen = pygame.display.set_mode((400, 300))
    pygame.display.set_caption("Настройка карты")
    font = pygame.font.SysFont('Arial', 24)
    small_font = pygame.font.SysFont('Arial', 18)
    
    width, height = 8, 8
    input_active = "width"
    width_text = "8"
    height_text = "8"
    running = True
    
    while running:
        screen.fill((240, 240, 240))
        
        # Заголовок
        title = font.render("Настройка размера карты", True, (0, 0, 0))
        screen.blit(title, (50, 30))
        
        # Поле ввода ширины
        width_label = small_font.render("Ширина:", True, (0, 0, 0))
        screen.blit(width_label, (50, 100))
        width_rect = pygame.Rect(150, 100, 100, 30)
        pygame.draw.rect(screen, (255, 255, 255), width_rect)
        pygame.draw.rect(screen, (0, 0, 0), width_rect, 2)
        width_surface = small_font.render(width_text, True, (0, 0, 0))
        screen.blit(width_surface, (width_rect.x + 5, width_rect.y + 5))
        
        # Поле ввода высоты
        height_label = small_font.render("Высота:", True, (0, 0, 0))
        screen.blit(height_label, (50, 150))
        height_rect = pygame.Rect(150, 150, 100, 30)
        pygame.draw.rect(screen, (255, 255, 255), height_rect)
        pygame.draw.rect(screen, (0, 0, 0), height_rect, 2)
        height_surface = small_font.render(height_text, True, (0, 0, 0))
        screen.blit(height_surface, (height_rect.x + 5, height_rect.y + 5))
        
        # Кнопка продолжения
        continue_rect = pygame.Rect(150, 200, 100, 40)
        pygame.draw.rect(screen, (0, 200, 0), continue_rect)
        pygame.draw.rect(screen, (0, 0, 0), continue_rect, 2)
        continue_text = small_font.render("Продолжить", True, (255, 255, 255))
        screen.blit(continue_text, (continue_rect.x + 10, continue_rect.y + 10))
        
        # Инструкция
        instruct = small_font.render("TAB - переключение, ENTER - подтвердить", True, (0, 0, 0))
        screen.blit(instruct, (50, 250))
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    input_active = "height" if input_active == "width" else "width"
                elif event.key == pygame.K_RETURN:
                    try:
                        width = int(width_text)
                        height = int(height_text)
                        if 5 <= width <= 20 and 5 <= height <= 20:
                            running = False
                        else:
                            print("Размер карты должен быть от 5x5 до 20x20")
                    except ValueError:
                        print("Введите корректные числа")
                elif event.key == pygame.K_BACKSPACE:
                    if input_active == "width":
                        width_text = width_text[:-1]
                    else:
                        height_text = height_text[:-1]
                else:
                    if event.unicode.isdigit():
                        if input_active == "width":
                            width_text += event.unicode
                        else:
                            height_text += event.unicode
            
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    if width_rect.collidepoint(event.pos):
                        input_active = "width"
                    elif height_rect.collidepoint(event.pos):
                        input_active = "height"
                    elif continue_rect.collidepoint(event.pos):
                        try:
                            width = int(width_text)
                            height = int(height_text)
                            if 5 <= width <= 20 and 5 <= height <= 20:
                                running = False
                        except ValueError:
                            pass
    
    pygame.quit()
    
    # Запускаем редактор карты
    editor = MapEditor(width, height)
    map_data = editor.run()
    pygame.quit()
    
    return map_data

class GameServer:
    def __init__(self, host='0.0.0.0', port=53000, map_data=None):
        self.host = host
        self.port = port
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.setblocking(0)
        
        self.clients = {}  # player_id -> (socket, addr, last_update)
        self.players = {}  # player_id -> player_data
        self.bullets = []
        self.running = True
        
        # Игровые данные
        if map_data:
            self.map_data = map_data
        else:
            self.map_data = self.create_default_map()
        
        # Автоматически генерируем точки спавна на пустых клетках
        self.spawn_points = self.generate_spawn_points()
        self.player_id_counter = 0
        
    def create_default_map(self):
        """Создает карту по умолчанию, если редактор не использовался"""
        return [
            [1, 1, 1, 1, 1, 1, 1, 1],
            [1, 0, 0, 0, 0, 0, 0, 1],
            [1, 0, 1, 0, 1, 0, 0, 1],
            [1, 0, 1, 0, 0, 0, 1, 1],
            [1, 0, 0, 0, 1, 0, 0, 1],
            [1, 0, 1, 0, 0, 0, 0, 1],
            [1, 0, 0, 0, 0, 1, 0, 1],
            [1, 1, 1, 1, 1, 1, 1, 1]
        ]
    
    def generate_spawn_points(self):
        """Генерирует точки спавна на пустых клетках карты"""
        spawn_points = []
        for y in range(len(self.map_data)):
            for x in range(len(self.map_data[0])):
                if self.map_data[y][x] == 0:  # Пустая клетка
                    # Добавляем координаты центра клетки
                    spawn_points.append((x * 50 + 25, y * 50 + 25))
        return spawn_points if spawn_points else [(100, 100), (300, 300)]
    
    def start(self):
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            print(f"Сервер запущен на {self.host}:{self.port}")
            print("Ожидание подключений...")
            
            # Основной цикл сервера
            while self.running:
                # Проверяем новые подключения
                self.accept_new_connections()
                
                # Читаем данные от клиентов
                self.read_client_data()
                
                # Обновляем игровое состояние
                self.update_game_state()
                
                # Отправляем обновления клиентам
                self.send_game_updates()
                
                # Не нагружаем CPU
                time.sleep(0.01)
                
        except Exception as e:
            print(f"Ошибка сервера: {e}")
        finally:
            self.stop()
    
    def accept_new_connections(self):
        try:
            # Проверяем новые подключения без блокировки
            ready, _, _ = select.select([self.server_socket], [], [], 0)
            if ready:
                client_socket, addr = self.server_socket.accept()
                client_socket.setblocking(0)
                
                # Создаем нового игрока
                player_id = self.player_id_counter
                self.player_id_counter += 1
                
                spawn = self.get_free_spawn()
                self.players[player_id] = {
                    'x': spawn[0],
                    'y': spawn[1],
                    'angle': random.uniform(0, 2 * math.pi),
                    'health': 100,
                    'alive': True,
                    'kills': 0,
                    'deaths': 0,
                    'color': self.get_random_color(),
                    'last_update': time.time(),
                    'respawn_time': 1
                }
                
                self.clients[player_id] = (client_socket, addr, time.time())
                print(f"Игрок {player_id} подключился с {addr}. Всего игроков: {len(self.players)}")
                
                # Отправляем начальные данные
                self.send_initial_data(player_id)
                time.sleep(0.1)
                self.send_game_updates()


                
        except Exception as e:
            print(f"Ошибка при принятии подключения: {e}")
    
    def read_client_data(self):
        disconnected_players = []
        
        for player_id, (client_socket, addr, _) in list(self.clients.items()):
            try:
                # Читаем все доступные данные
                data = b""
                while True:
                    try:
                        chunk = client_socket.recv(1024)
                        if not chunk:
                            break
                        data += chunk
                    except BlockingIOError:
                        break
                
                if data:
                    self.process_client_data(player_id, data.decode('utf-8'))
                    # Обновляем время последней активности
                    self.clients[player_id] = (client_socket, addr, time.time())
                    
            except ConnectionResetError:
                disconnected_players.append(player_id)
            except Exception as e:
                print(f"Ошибка чтения от игрока {player_id}: {e}")
                disconnected_players.append(player_id)
        
        # Удаляем отключившихся игроков
        for player_id in disconnected_players:
            self.remove_player(player_id)
    
    def process_client_data(self, player_id, data):
        try:
            messages = data.split('|')
            for message in messages:
                if not message.strip():
                    continue
                    
                if message.startswith("PLAYER_UPDATE:"):
                    parts = message.split(":")
                    if len(parts) >= 6:
                        x, y, angle = map(float, parts[1:4])
                        # health и alive игнорируем — сервер сам управляет ими
                        if player_id in self.players:
                            player = self.players[player_id]
                            player.update({
                                'x': x,
                                'y': y,
                                'angle': angle,
                                'last_update': time.time()
                            })

                            
                elif message.startswith("BULLET:"):
                    parts = message.split(":")
                    if len(parts) >= 4:
                        x, y, angle = map(float, parts[1:4])
                        self.bullets.append({
                            'x': x,
                            'y': y,
                            'angle': angle,
                            'player_id': player_id,
                            'created': time.time()
                        })
        except Exception as e:
            print(f"Ошибка обработки данных от игрока {player_id}: {e}")
    
    def update_game_state(self):
        # Обновляем пули
        self.update_bullets()
        
        # Проверяем коллизии
        self.check_collisions()
        
        # Обрабатываем респавн
        self.handle_respawns()
        
        # Удаляем старые пули
        current_time = time.time()
        self.bullets = [b for b in self.bullets if current_time - b['created'] < 5]
        
        # Удаляем неактивных игроков (таймаут 30 секунд)
        self.cleanup_inactive_players()
    
    def update_bullets(self):
        for bullet in self.bullets:
            bullet['x'] += math.cos(bullet['angle']) * 8
            bullet['y'] += math.sin(bullet['angle']) * 8
    
    def check_collisions(self):
        current_bullets = self.bullets.copy()
        
        for bullet in current_bullets:
            if bullet not in self.bullets:
                continue
                
            # Проверка столкновений пуль со стенами
            map_x, map_y = int(bullet['x'] / 50), int(bullet['y'] / 50)
            if (0 <= map_x < len(self.map_data[0]) and 
                0 <= map_y < len(self.map_data) and 
                self.map_data[map_y][map_x] == 1):
                if bullet in self.bullets:
                    self.bullets.remove(bullet)
                continue
                
            # Проверка попадания в игроков
            for target_id, target in self.players.items():
                if (target_id != bullet['player_id'] and 
                    target['alive'] and
                    self.distance(bullet['x'], bullet['y'], target['x'], target['y']) < 20):
                    
                    target['health'] -= 25
                    if target['health'] <= 0:
                        target['alive'] = False
                        target['deaths'] += 1
                        target['health'] = 0
                        target['respawn_time'] = time.time()
                        
                        # Увеличиваем счет убийцы
                        if bullet['player_id'] in self.players:
                            self.players[bullet['player_id']]['kills'] += 1
                            print(f"Игрок {bullet['player_id']} убил игрока {target_id}")
                    
                    if bullet in self.bullets:
                        self.bullets.remove(bullet)
                    break
    
    def handle_respawns(self):
        current_time = time.time()
        for player_id, player in self.players.items():
            if not player['alive'] and current_time - player['respawn_time'] > 3:
                self.respawn_player(player_id)
    
    def respawn_player(self, player_id):
        if player_id not in self.players:
            return
        
        player = self.players[player_id]
        
         #Если уже жив — не респавним
        if player['alive']:
            return
        
        spawn = self.get_free_spawn()
        player.update({
            'x': spawn[0],
            'y': spawn[1],
            'angle': random.uniform(0, 2 * math.pi),
            'health': 100,
            'alive': True,
            'respawn_time': time.time()  # отметим, что респавн был
        })
        print(f"Игрок {player_id} возрожден на позиции {spawn}")

    
    def cleanup_inactive_players(self):
        current_time = time.time()
        inactive_players = []
        
        for player_id, (_, _, last_update) in self.clients.items():
            if current_time - last_update > 30:  # 30 секунд без активности
                inactive_players.append(player_id)
        
        for player_id in inactive_players:
            print(f"Игрок {player_id} неактивен, удаляем...")
            self.remove_player(player_id)
    
    def send_game_updates(self):
        if not self.clients:
            return
            
        # Подготавливаем данные игры
        game_state = self.prepare_game_state()
        
        # Отправляем всем подключенным клиентам
        disconnected_players = []
        
        for player_id, (client_socket, addr, _) in list(self.clients.items()):
            try:
                client_socket.send(game_state.encode('utf-8'))
            except Exception as e:
                print(f"Ошибка отправки игроку {player_id}: {e}")
                disconnected_players.append(player_id)
        
        # Удаляем отключившихся игроков
        for player_id in disconnected_players:
            self.remove_player(player_id)
    
    def prepare_game_state(self):
        # Собираем данные игроков
        players_data = "PLAYERS:"
        for player_id, player in self.players.items():
            players_data += f"{player_id}:{player['x']}:{player['y']}:{player['angle']}:{player['health']}:{int(player['alive'])}:{player['kills']}:{player['deaths']}:{player['color'][0]}:{player['color'][1]}:{player['color'][2]};"
        
        # Собираем данные пуль
        bullets_data = "BULLETS:"
        for bullet in self.bullets:
            bullets_data += f"{bullet['x']}:{bullet['y']}:{bullet['angle']}:{bullet['player_id']};"
        
        return players_data + "|" + bullets_data + "|"
    
    def send_initial_data(self, player_id):
        if player_id not in self.clients:
            return
            
        client_socket, addr, _ = self.clients[player_id]
        
        try:
            # Отправляем данные карты
            map_data = "MAP:" + ",".join([",".join(map(str, row)) for row in self.map_data])
            client_socket.send((map_data + "|").encode('utf-8'))
            
            # Отправляем начальные данные игрока
            player_data = f"PLAYER_INIT:{player_id}:{self.players[player_id]['color'][0]}:{self.players[player_id]['color'][1]}:{self.players[player_id]['color'][2]}"
            client_socket.send((player_data + "|").encode('utf-8'))
            
            print(f"Отправлены начальные данные игроку {player_id}")
            
        except Exception as e:
            print(f"Ошибка отправки начальных данных игроку {player_id}: {e}")
            self.remove_player(player_id)
    
    def get_free_spawn(self):
        available_spawns = self.spawn_points.copy()
        random.shuffle(available_spawns)
        
        for spawn in available_spawns:
            spawn_free = True
            for player_id, player in self.players.items():
                if (player['alive'] and 
                    self.distance(spawn[0], spawn[1], player['x'], player['y']) < 50):
                    spawn_free = False
                    break
            if spawn_free:
                return spawn
        
        return random.choice(self.spawn_points)
    
    def get_random_color(self):
        colors = [
            (0, 0, 255),    # Синий
            (255, 0, 0),    # Красный
            (0, 255, 0),    # Зеленый
            (255, 255, 0),  # Желтый
            (255, 0, 255),  # Пурпурный
            (0, 255, 255),  # Голубой
            (255, 165, 0),  # Оранжевый
            (128, 0, 128)   # Фиолетовый
        ]
        return random.choice(colors)
    
    def distance(self, x1, y1, x2, y2):
        return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    
    def remove_player(self, player_id):
        if player_id in self.clients:
            try:
                self.clients[player_id][0].close()
            except:
                pass
            del self.clients[player_id]
        
        if player_id in self.players:
            del self.players[player_id]
        
        print(f"Игрок {player_id} удален. Осталось игроков: {len(self.players)}")
    
    def stop(self):
        print("Остановка сервера...")
        self.running = False
        
        for player_id in list(self.clients.keys()):
            self.remove_player(player_id)
        
        try:
            self.server_socket.close()
        except:
            pass
        
        print("Сервер остановлен")

if __name__ == "__main__":
    print("=== FPS Game Server ===")
    print("1. Использовать редактор карты")
    print("2. Использовать карту по умолчанию")
    print("3. Выйти")
    
    choice = input("Выберите опцию (1-3): ").strip()
    
    if choice == "1":
        print("Запуск редактора карты...")
        map_data = get_map_from_editor()
        if map_data:
            print("Карта создана! Запуск сервера...")
            server = GameServer(map_data=map_data)
        else:
            print("Редактор закрыт. Используем карту по умолчанию.")
            server = GameServer()
    elif choice == "2":
        print("Используем карту по умолчанию. Запуск сервера...")
        server = GameServer()
    else:
        print("Выход.")
        sys.exit()
    
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nОстановка по команде пользователя")
        server.stop()