import os
import random
import unicodedata
import uuid
from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
from werkzeug.security import check_password_hash, generate_password_hash
from database import Database
from models import Jogador, Sala

app = Flask(__name__)

UPLOAD_FOLDER = os.path.abspath(os.path.dirname(__file__))
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = b'\xe1\xe6\x08\xec\xd7\x1a*g\xd1\x990\xf9T\xe6\x03\xe6\xddu\x95\xda\xa3\x9c\x0c\x7f'

db = Database()
socketio = SocketIO(app, async_mode='threading')

@app.teardown_appcontext
def close_db(e):
    db_conn = g.pop('db', None)
    if db_conn is not None:
        db_conn.close()

active_users = {}
rooms_data = {}

PALAVRAS = {
    'Verbos': ['Correr', 'Beber', 'Voar', 'Chorar', 'Dirigir', 'Cozinhar', 'Pescar', 'Bocejar', 'Escalar', 'Tropeçar', 'Pular', 'Cantar', 'Dançar', 'Dormir', 'Escrever', 'Estudar', 'Nadam', 'Pentear', 'Sorrir', 'Aplaudir', 'Abraçar', 'Chutar', 'Soprar', 'Varrer', 'Costurar', 'Digitar', 'Espirrar', 'Empurrar', 'Puxar', 'Cavar', 'Pintar', 'Rasgar', 'Morder', 'Beijar', 'Derreter', 'Brilhar', 'Sumir', 'Flutuar'],
    'Gerais': ['Chuva', 'Hospital', 'Praia', 'Cinema', 'Carnaval', 'Vulcão', 'Biblioteca', 'Eclipse', 'Labirinto', 'Piquenique', 'Vento', 'Fogo', 'Gelo', 'Deserto', 'Floresta', 'Castelo', 'Fazenda', 'Espaço', 'Cemitério', 'Aeroporto', 'Trânsito', 'Casamento', 'Aniversário', 'Acampamento', 'Teatro', 'Cachoeira', 'Furacão', 'Terremoto', 'Arco-íris', 'Caverna'],
    'Animais': ['Gato', 'Cobra', 'Girafa', 'Tubarão', 'Coruja', 'Tamanduá', 'Camaleão', 'Pinguim', 'Jacaré', 'Água-viva', 'Macaco', 'Elefante', 'Leão', 'Urso', 'Cavalo', 'Coelho', 'Galinha', 'Rato', 'Raposa', 'Baleia', 'Golfinho', 'Tartaruga', 'Formiga', 'Aranha', 'Mosquito', 'Morcego', 'Caranguejo', 'Flamingo', 'Polvo', 'Esquilo'],
    'Comidas': ['Pizza', 'Bolo', 'Pipoca', 'Coxinha', 'Sorvete', 'Lasanha', 'Melancia', 'Guacamole', 'Feijoada', 'Estrogonofe', 'Hambúrguer', 'Pastel', 'Chocolate', 'Pudim', 'Espaguete', 'Sushi', 'Salada', 'Ovo', 'Queijo', 'Pão', 'Maçã', 'Banana', 'Morango', 'Abacaxi', 'Churrasco', 'Gelatina', 'Panqueca', 'Sopa', 'Batata', 'Tapioca'],
    'Objetos': ['Mesa', 'Chave', 'Espelho', 'Celular', 'Relógio', 'Grampeador', 'Telescópio', 'Caneta', 'Guarda-chuva', 'Ampulheta', 'Cadeira', 'Cama', 'Sofá', 'Televisão', 'Computador', 'Lápis', 'Caderno', 'Garrafa', 'Copo', 'Faca', 'Colher', 'Garfo', 'Mochila', 'Tesoura', 'Almofada', 'Martelo', 'Lanterna', 'Escova', 'Travesseiro', 'Violão']
}

def remove_accents(input_str):
    nfkd_form = unicodedata.normalize('NFKD', input_str)
    return u"".join([c for c in nfkd_form if not unicodedata.combining(c)]).lower()

def levenshtein(s1, s2):
    s1, s2 = remove_accents(s1), remove_accents(s2)
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
        prev = curr
    return prev[-1]

def is_maintenance():
    status = db.execute_query('SELECT manutencao FROM status')
    if status and status[0]['manutencao'] == 1:
        return True
    return False

def check_name_in_use(name):
    if db.execute_query('SELECT id FROM jogadores WHERE nome = ?', name):
        return True
    for user in active_users.values():
        if user['name'].lower() == name.lower():
            return True
    return False

def init_room(room_code):
    if room_code not in rooms_data:
        rooms_data[room_code] = {
            'state': 'LIVRE',
            'players': {},
            'history_free': [],
            'history_match': [],
            'votes_start': set(),
            'votes_time': {},
            'votes_cat': {},
            'custom_words': [],
            'custom_cat_name': '',
            'game': {
                'match_players': [],
                'scores': {},
                'drawer_idx': -1,
                'word': '',
                'turn_timer': 0,
                'time_limit': 60,
                'correct_guesses': set(),
                'hints': 0,
                'reports': set(),
                'draw_started': False
            }
        }

def get_room_players(room_code):
    room = rooms_data.get(room_code)
    if not room: return []
    return [{'sid': sid, 'id': d['id'], 'name': d['name'], 'is_admin': d['is_admin'], 'score': room['game']['scores'].get(sid, 0), 'in_match': sid in room['game']['match_players']} for sid, d in room['players'].items()]

def assign_admin(room_code):
    room = rooms_data.get(room_code)
    if room and room['players']:
        if not any(p['is_admin'] for p in room['players'].values()):
            first_sid = list(room['players'].keys())[0]
            room['players'][first_sid]['is_admin'] = True
            emit('new_msg', {'name': 'SISTEMA', 'text': f'{room["players"][first_sid]["name"]} foi promovido a Admin.'}, to=room_code)

def update_ui(room_code):
    room = rooms_data.get(room_code)
    if not room: return
    p_list = get_room_players(room_code)
    emit('update_players', {'players': p_list, 'count': len(room['players'])}, to=room_code)
    emit('room_state_update', {
        'state': room['state'],
        'votes_start': len(room['votes_start']),
        'total_players': len(room['players']),
        'votes_time': room['votes_time'],
        'votes_cat': room['votes_cat'],
        'custom_name': room['custom_cat_name'],
        'custom_words': room['custom_words'],
        'drawer': room['game']['match_players'][room['game']['drawer_idx']] if room['game']['match_players'] and room['game']['drawer_idx'] >= 0 else None,
        'time_left': room['game']['turn_timer']
    }, to=room_code)

def end_match(room_code):
    room = rooms_data.get(room_code)
    if not room: return
    room['state'] = 'LIVRE'
    room['history_match'] = []
    room['votes_start'].clear()
    room['votes_time'].clear()
    room['votes_cat'].clear()
    room['custom_words'] = []
    room['game'] = {
        'match_players': [], 'scores': {}, 'drawer_idx': -1, 'word': '', 
        'turn_timer': 0, 'time_limit': 60, 'correct_guesses': set(), 
        'hints': 0, 'reports': set(), 'draw_started': False
    }
    emit('new_msg', {'name': 'SISTEMA', 'text': 'A partida acabou.'}, to=room_code)
    update_ui(room_code)

def next_turn(room_code, reason="Tempo esgotado"):
    room = rooms_data.get(room_code)
    if not room or room['state'] != 'PLAYING': return
    
    emit('turn_ended', {'reason': reason, 'word': room['game']['word']}, to=room_code)
    room['history_match'] = []
    emit('sync_history', {'mode': 'match', 'data': []}, to=room_code)
    
    room['game']['correct_guesses'].clear()
    room['game']['reports'].clear()
    room['game']['hints'] = 0
    room['game']['word'] = ''
    room['game']['draw_started'] = False
    
    room['game']['drawer_idx'] = (room['game']['drawer_idx'] + 1) % len(room['game']['match_players'])
    drawer_sid = room['game']['match_players'][room['game']['drawer_idx']]
    
    cat_name = max(room['votes_cat'], key=room['votes_cat'].get) if room['votes_cat'] else 'Verbos'
    word_pool = room['custom_words'] if cat_name == 'Personalizada' else PALAVRAS[cat_name]
    choices = random.sample([w for w in word_pool if isinstance(w, str)], min(2, len(word_pool)))
    
    room['game']['turn_timer'] = 15
    emit('choose_word', {'choices': choices}, to=drawer_sid)
    update_ui(room_code)

def game_tick(room_code):
    room = rooms_data.get(room_code)
    if not room or room['state'] != 'PLAYING': return
    
    if room['game']['turn_timer'] > 0:
        room['game']['turn_timer'] -= 1
        emit('tick', {'time': room['game']['turn_timer']}, to=room_code)
        
        if room['game']['word'] and not room['game']['draw_started'] and room['game']['turn_timer'] == room['game']['time_limit'] - 10:
            next_turn(room_code, "Jogador inativo.")
            return
            
        socketio.start_background_task(target=lambda: socketio.sleep(1) or game_tick(room_code))
    else:
        if not room['game']['word']:
            next_turn(room_code, "Jogador pulou a vez.")
        else:
            next_turn(room_code, "Tempo esgotado.")

@socketio.on('join_game_room')
def handle_join(data):
    room_code = data.get('room_code')
    uid, nome = session.get('id'), session.get('nome')
    if not room_code or not uid: return
    
    init_room(room_code)
    active_users[request.sid] = {'id': uid, 'name': nome, 'room': room_code}
    join_room(room_code)
    
    is_admin = len(rooms_data[room_code]['players']) == 0
    rooms_data[room_code]['players'][request.sid] = {'id': uid, 'name': nome, 'is_admin': is_admin}
    
    update_ui(room_code)
    
    if rooms_data[room_code]['state'] != 'LIVRE':
        emit('spectator_prompt', to=request.sid)
    else:
        emit('user_join', {'name': nome}, to=room_code)
    
    emit('sync_history', {'mode': 'free', 'data': rooms_data[room_code]['history_free']}, to=request.sid)
    if rooms_data[room_code]['state'] == 'PLAYING':
        emit('sync_history', {'mode': 'match', 'data': rooms_data[room_code]['history_match']}, to=request.sid)

@socketio.on('disconnect')
def handle_disconnect():
    user = active_users.pop(request.sid, None)
    if user:
        room_code = user['room']
        room = rooms_data.get(room_code)
        if room and request.sid in room['players']:
            name = room['players'][request.sid]['name']
            del room['players'][request.sid]
            
            if request.sid in room['game']['match_players']:
                room['game']['match_players'].remove(request.sid)
                if len(room['game']['match_players']) < 2 and room['state'] == 'PLAYING':
                    end_match(room_code)
            
            assign_admin(room_code)
            if len(room['players']) == 0:
                del rooms_data[room_code]
                db.execute_non_query('DELETE FROM salas WHERE codigo = ?', room_code)
            else:
                update_ui(room_code)
                if room['state'] == 'LIVRE':
                    emit('user_leave', {'name': name}, to=room_code)

@socketio.on('promote_admin')
def promote(data):
    user = active_users.get(request.sid)
    if user and rooms_data[user['room']]['players'][request.sid]['is_admin']:
        tsid = data.get('target_sid')
        if tsid in rooms_data[user['room']]['players']:
            rooms_data[user['room']]['players'][tsid]['is_admin'] = True
            emit('new_msg', {'name': 'SISTEMA', 'text': f'{rooms_data[user["room"]]["players"][tsid]["name"]} foi promovido a Admin.'}, to=user['room'])
            update_ui(user['room'])

@socketio.on('kick_player')
def kick(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if user and room['players'][request.sid]['is_admin']:
        tsid = data.get('target_sid')
        mode = data.get('mode', 'room')
        if tsid in room['players'] and not room['players'][tsid]['is_admin']:
            if mode == 'match' and tsid in room['game']['match_players']:
                room['game']['match_players'].remove(tsid)
                emit('kicked_from_match', to=tsid)
                update_ui(user['room'])
            elif mode == 'room':
                emit('kicked_from_room', to=tsid)

@socketio.on('vote_start')
def vote_start():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room or room['state'] != 'LIVRE': return
    if request.sid in room['votes_start']:
        room['votes_start'].remove(request.sid)
    else:
        room['votes_start'].add(request.sid)
    update_ui(user['room'])

@socketio.on('admin_start_match')
def admin_start():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if user and room['players'][request.sid]['is_admin'] and room['state'] == 'LIVRE':
        room['state'] = 'VOTING_TIME'
        room['game']['match_players'] = list(room['players'].keys())
        for sid in room['game']['match_players']:
            room['game']['scores'][sid] = 0
        update_ui(user['room'])

@socketio.on('vote_option')
def vote_opt(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room or request.sid not in room['game']['match_players']: return
    
    cat = data.get('category')
    opt = data.get('option')
    
    if room['state'] == 'VOTING_TIME' and cat == 'time':
        for k in room['votes_time']:
            if request.sid in room['votes_time'][k]: room['votes_time'][k].remove(request.sid)
        if opt not in room['votes_time']: room['votes_time'][opt] = set()
        room['votes_time'][opt].add(request.sid)
        
        total = sum(len(v) for v in room['votes_time'].values())
        if total >= len(room['game']['match_players']) / 2:
            room['game']['time_limit'] = 45 if max(room['votes_time'], key=lambda k: len(room['votes_time'][k])) == 'Rapido' else 60
            room['state'] = 'VOTING_CATEGORY'
            
    elif room['state'] == 'VOTING_CATEGORY' and cat == 'category':
        for k in room['votes_cat']:
            if request.sid in room['votes_cat'][k]: room['votes_cat'][k].remove(request.sid)
        if opt not in room['votes_cat']: room['votes_cat'][opt] = set()
        room['votes_cat'][opt].add(request.sid)
        
        total = sum(len(v) for v in room['votes_cat'].values())
        if total >= len(room['game']['match_players']) / 2:
            chosen = max(room['votes_cat'], key=lambda k: len(room['votes_cat'][k]))
            if chosen == 'Personalizada':
                room['state'] = 'CUSTOM_WORDS'
            else:
                room['state'] = 'PLAYING'
                emit('new_msg', {'name': 'SISTEMA', 'text': 'Uma partida Gartic começou.'}, to=user['room'])
                random.shuffle(room['game']['match_players'])
                next_turn(user['room'])
                
    update_ui(user['room'])

@socketio.on('set_custom_name')
def set_custom_name(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if user and room['players'][request.sid]['is_admin'] and room['state'] == 'CUSTOM_WORDS':
        room['custom_cat_name'] = data.get('name', '')
        update_ui(user['room'])

@socketio.on('add_custom_word')
def add_custom_word(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if room and room['state'] == 'CUSTOM_WORDS' and request.sid in room['game']['match_players']:
        word = data.get('word', '').strip()
        if word and word not in room['custom_words']:
            room['custom_words'].append(word)
            update_ui(user['room'])

@socketio.on('remove_custom_word')
def rem_custom_word(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if user and room['players'][request.sid]['is_admin'] and room['state'] == 'CUSTOM_WORDS':
        word = data.get('word')
        if word in room['custom_words']:
            room['custom_words'].remove(word)
            update_ui(user['room'])

@socketio.on('start_custom_match')
def start_custom():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if user and room['players'][request.sid]['is_admin'] and room['state'] == 'CUSTOM_WORDS':
        room['state'] = 'PLAYING'
        emit('new_msg', {'name': 'SISTEMA', 'text': 'Uma partida Gartic começou.'}, to=user['room'])
        random.shuffle(room['game']['match_players'])
        next_turn(user['room'])

@socketio.on('word_chosen')
def word_chosen(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if room and room['state'] == 'PLAYING' and request.sid == room['game']['match_players'][room['game']['drawer_idx']]:
        room['game']['word'] = data.get('word')
        room['game']['turn_timer'] = room['game']['time_limit']
        emit('word_to_draw', {'word': room['game']['word']}, to=request.sid)
        socketio.start_background_task(target=lambda: game_tick(user['room']))

@socketio.on('skip_turn')
def skip_turn():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if room and room['state'] == 'PLAYING' and request.sid == room['game']['match_players'][room['game']['drawer_idx']]:
        next_turn(user['room'], "Jogador pulou a vez.")

@socketio.on('draw')
def handle_draw(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room: return
    
    mode = data.get('target_mode', 'free')
    hist = room['history_match'] if mode == 'match' else room['history_free']
    
    if mode == 'match':
        if room['state'] != 'PLAYING' or request.sid != room['game']['match_players'][room['game']['drawer_idx']]: return
        room['game']['draw_started'] = True

    stroke_id = data.get('stroke_id')
    is_new = not any(s['id'] == stroke_id for s in hist)
    if is_new:
        hist[:] = [s for s in hist if not (s['user_id'] == user['id'] and s['undone'])]
        hist.append({'id': stroke_id, 'user_id': user['id'], 'color': data['color'], 'size': data['size'], 'type': data['type'], 'segments': [], 'undone': False})
    else:
        next(s for s in reversed(hist) if s['id'] == stroke_id)['segments'].append({'x0': data['x0'], 'y0': data['y0'], 'x1': data['x1'], 'y1': data['y1']})
        
    emit('server_draw', data, to=user['room'], include_self=False)

@socketio.on('clear_canvas')
def clear_canvas(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room: return
    mode = data.get('target_mode', 'free')
    if mode == 'match' and (room['state'] != 'PLAYING' or request.sid != room['game']['match_players'][room['game']['drawer_idx']]): return
    
    if mode == 'match': room['history_match'] = []
    else: room['history_free'] = []
    emit('sync_history', {'mode': mode, 'data': []}, to=user['room'])

@socketio.on('undo')
def handle_undo(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room: return
    mode = data.get('target_mode', 'free')
    if mode == 'match' and request.sid != room['game']['match_players'][room['game']['drawer_idx']]: return
    
    hist = room['history_match'] if mode == 'match' else room['history_free']
    active = [s for s in hist if s['user_id'] == user['id'] and not s['undone']]
    if active:
        active[-1]['undone'] = True
        emit('sync_history', {'mode': mode, 'data': hist}, to=user['room'])

@socketio.on('give_hint')
def give_hint():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if room and room['state'] == 'PLAYING' and request.sid == room['game']['match_players'][room['game']['drawer_idx']]:
        word = room['game']['word']
        if room['game']['hints'] == 0:
            hint = " ".join(["_" if c != " " and c != "-" else c for c in word])
        else:
            revealed = max(1, len(word) // 3)
            if room['game']['hints'] > revealed: return
            idxs = random.sample([i for i, c in enumerate(word) if c != " " and c != "-"], room['game']['hints'])
            hint = " ".join([c if i in idxs or c == " " or c == "-" else "_" for i, c in enumerate(word)])
        
        room['game']['hints'] += 1
        emit('show_hint', {'hint': hint}, to=user['room'])

@socketio.on('chat_msg')
def chat_msg(data):
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if not room: return
    text = data.get('text', '').strip()
    if not text: return
    
    if room['state'] == 'PLAYING' and request.sid in room['game']['match_players']:
        if request.sid == room['game']['match_players'][room['game']['drawer_idx']]: return
        
        word = room['game']['word']
        if word:
            dist = levenshtein(text, word)
            if dist == 0:
                if request.sid not in room['game']['correct_guesses']:
                    room['game']['correct_guesses'].add(request.sid)
                    points = max(5, room['game']['turn_timer'])
                    room['game']['scores'][request.sid] += points
                    room['game']['scores'][room['game']['match_players'][room['game']['drawer_idx']]] += 2
                    emit('new_msg', {'name': 'SISTEMA', 'text': f'{user["name"]} acertou!', 'color': '#00ff00'}, to=user['room'])
                    emit('guess_correct', {'word': word}, to=request.sid)
                    update_ui(user['room'])
                    
                    if room['game']['scores'][request.sid] >= 100:
                        emit('new_msg', {'name': 'SISTEMA', 'text': f'{user["name"]} VENCEU A PARTIDA!'}, to=user['room'])
                        end_match(user['room'])
                    elif len(room['game']['correct_guesses']) >= len(room['game']['match_players']) - 1:
                        next_turn(user['room'], "Todos acertaram!")
                return
            elif dist <= 2:
                msg = "Quase!" if dist == 1 else "Perto!"
                emit('guess_float', {'name': user['name'], 'text': text, 'feedback': msg}, to=request.sid)
                return
            
        emit('guess_float', {'name': user['name'], 'text': text}, to=user['room'], include_self=False)
        emit('guess_float', {'name': 'Você', 'text': text}, to=request.sid)
    else:
        emit('new_msg', {'name': user['name'], 'text': text}, to=user['room'])

@socketio.on('report_draw')
def report_draw():
    user = active_users.get(request.sid)
    room = rooms_data.get(user['room'])
    if room and room['state'] == 'PLAYING' and request.sid in room['game']['match_players']:
        room['game']['reports'].add(request.sid)
        if len(room['game']['reports']) > len(room['game']['match_players']) / 2:
            next_turn(user['room'], "Desenho denunciado pela maioria.")

def init_db():
    db.execute_non_query("CREATE TABLE IF NOT EXISTS jogadores (id INTEGER PRIMARY KEY AUTOINCREMENT, nome VARCHAR(255) NOT NULL, login VARCHAR(100) NOT NULL, senha VARCHAR(255) NOT NULL)")
    db.execute_non_query("CREATE TABLE IF NOT EXISTS salas (id INTEGER PRIMARY KEY AUTOINCREMENT, nome VARCHAR(255) NOT NULL, codigo CHAR(6) NOT NULL)")
    db.execute_non_query("CREATE TABLE IF NOT EXISTS status (manutencao INTEGER DEFAULT 0)")
    if not db.execute_query('SELECT manutencao FROM status'): db.execute_non_query('INSERT INTO status (manutencao) VALUES (0)')
    db.execute_non_query('DELETE FROM salas') 

with app.app_context(): init_db()

@app.route('/login')
def login(): return render_template("manutencao.html") if is_maintenance() else render_template("login.html")

@app.route('/cadastro')
def cadastro(): return render_template("manutencao.html") if is_maintenance() else render_template("cadastro.html")

@app.route('/cadastrar', methods=["POST"])
def cadastrar():
    if is_maintenance(): return render_template("manutencao.html")
    name, login_user, password = request.form.get('nome', '').strip(), request.form.get('login', '').strip(), request.form.get('senha')
    if not name or not login_user or not password:
        flash('Todos os campos são obrigatórios.', 'erro')
        return redirect(url_for('cadastro'))
    if check_name_in_use(name):
        flash('Este nome já está em uso.', 'erro')
        return redirect(url_for('cadastro'))
    if db.execute_query('SELECT id FROM jogadores WHERE login = ?', login_user):
        flash('Este login já está em uso.', 'erro')
        return redirect(url_for('cadastro'))
    db.execute_non_query('INSERT INTO jogadores (nome, login, senha) VALUES (?, ?, ?)', name, login_user, generate_password_hash(password))
    new_user = db.execute_query('SELECT id, nome FROM jogadores WHERE login = ?', login_user)
    if new_user:
        session['id'], session['nome'] = new_user[0]['id'], new_user[0]['nome']
        return redirect(url_for('index'))
    return redirect(url_for('cadastro'))

@app.route('/entrar', methods=['POST'])
def entrar():
    if is_maintenance(): return render_template("manutencao.html")
    login_user, password = request.form.get('login'), request.form.get('senha')
    if not login_user or not password:
        flash('Preencha o login e a senha.', 'erro')
        return redirect(url_for('login'))
    data = db.execute_query('SELECT * FROM jogadores WHERE login = ?', login_user)
    if data and check_password_hash(data[0]['senha'], password):
        if check_name_in_use(data[0]['nome']):
            flash('Sua conta já está logada em outra sessão ativa.', 'erro')
            return redirect(url_for('login'))
        session['id'], session['nome'] = data[0]['id'], data[0]['nome']
        return redirect(url_for('index'))
    flash('Login ou senha incorretos.', 'erro')
    return redirect(url_for('login'))

@app.route('/entrar_convidado', methods=['POST'])
def entrar_convidado():
    if is_maintenance(): return render_template("manutencao.html")
    name = request.form.get('nome_convidado', '').strip()
    if not name:
        flash('Digite um nome para entrar.', 'erro')
        return redirect(url_for('login'))
    if check_name_in_use(name):
        flash('Este nome já está em uso. Escolha outro.', 'erro')
        return redirect(url_for('login'))
    session['id'] = 'guest_' + str(uuid.uuid4())
    session['nome'] = name
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def index():
    if is_maintenance(): return render_template("manutencao.html")
    if 'id' not in session: return redirect(url_for('login'))
    return render_template("index.html", user_name=session.get('nome'))

@app.route('/criar_sala_action', methods=['POST'])
def criar_sala_action():
    if 'id' not in session: return {"status": "erro", "mensagem": "Não autorizado"}, 401
    nome_sala, codigo_sala = request.form.get('nome_sala', '').strip(), request.form.get('codigo_sala', '').strip()
    if not nome_sala or len(codigo_sala) != 6 or not codigo_sala.isdigit(): return {"status": "erro", "mensagem": "Dados inválidos."}, 400
    if db.execute_query('SELECT id FROM salas WHERE codigo = ?', codigo_sala): return {"status": "erro", "mensagem": "Este código já existe."}, 400
    db.execute_non_query('INSERT INTO salas (nome, codigo) VALUES (?, ?)', nome_sala, codigo_sala)
    return {"status": "sucesso", "nome": nome_sala, "codigo": codigo_sala}

@app.route('/entrar_sala_action', methods=['POST'])
def entrar_sala_action():
    if 'id' not in session: return {"status": "erro", "mensagem": "Não autorizado"}, 401
    codigo_sala = request.form.get('codigo_sala', '').strip()
    if len(rooms_data.get(codigo_sala, {}).get('players', {})) >= 15: return {"status": "erro", "mensagem": "A sala está cheia."}, 400
    dados = db.execute_query('SELECT nome, codigo FROM salas WHERE codigo = ?', codigo_sala)
    if dados: return {"status": "sucesso", "nome": dados[0]['nome'], "codigo": dados[0]['codigo']}
    return {"status": "erro", "mensagem": "Sala não encontrada."}, 404

if __name__ == '__main__':
    socketio.run(app, debug=True)