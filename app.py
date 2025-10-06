from flask import Flask, render_template, request, session, jsonify
import random
import time

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-this-in-production'

# 主色列表
COLORS = ['red', 'blue', 'green', 'yellow', 'orange', 'purple', 'black', 'white']
COLOR_NAMES = {'red': 'RED', 'blue': 'BLUE', 'green': 'GREEN', 'yellow': 'YELLOW',
               'orange': 'ORANGE', 'purple': 'PURPLE', 'black': 'BLACK', 'white': 'WHITE'}

def init_session():
    if 'game_started' not in session:
        session['game_started'] = False
        session['question_num'] = 0
        session['times'] = [0.0] * 10
        session['errors'] = [0] * 10
        session['start_time'] = None
        session['current_correct'] = None
        session['options'] = []
        session['disabled_until'] = 0

@app.route('/')
def index():
    init_session()
    return render_template('index.html', COLORS=COLORS, COLOR_NAMES=COLOR_NAMES)

@app.route('/get_state')
def get_state():
    init_session()
    return jsonify(get_current_state())

@app.route('/start', methods=['POST'])
def start_game():
    init_session()
    session['game_started'] = True
    session['question_num'] = 1
    session['start_time'] = time.time()
    session['current_correct'] = random.choice(COLORS)
    session['options'] = get_options(session['current_correct'])
    session['disabled_until'] = 0
    session['times'] = [0.0] * 10
    session['errors'] = [0] * 10
    return jsonify(get_current_state())

@app.route('/select', methods=['POST'])
def select_color():
    init_session()
    if not session.get('game_started'):
        return jsonify({'error': 'Game not started'})

    now = time.time()
    if now < session['disabled_until']:
        return jsonify({'error': 'Buttons disabled'})

    selected = request.form['color']
    q_idx = session['question_num'] - 1

    if selected == session['current_correct']:
        # 答對：記錄時間
        session['times'][q_idx] = round(now - session['start_time'], 1)
        if session['question_num'] >= 10:
            session['game_started'] = False
            state = get_current_state()
            state['finished'] = True  # 強制設 finished
            return jsonify(state)
        else:
            # 下一題
            session['question_num'] += 1
            session['start_time'] = now
            session['current_correct'] = random.choice(COLORS)
            session['options'] = get_options(session['current_correct'])
            session['disabled_until'] = 0
            return jsonify(get_current_state())
    else:
        # 答錯：累計錯誤，禁用 2 秒
        session['errors'][q_idx] += 1
        session['disabled_until'] = now + 2
        return jsonify({'correct': False, **get_current_state()})

def get_current_state():
    if not session.get('game_started', False) or session['question_num'] >= 10:
        # 遊戲結束（包括剛完 10 題）
        total_time = sum(session['times'])
        avg_time = round(total_time / 10, 1) if total_time > 0 else 0
        total_errors = sum(session['errors'])
        return {
            'finished': True,
            'stats': {
                'total_time': total_time,
                'avg_time': avg_time,
                'total_errors': total_errors,
                'times': session['times'],
                'errors': session['errors']
            }
        }
    else:
        # 遊戲中
        return {
            'game_started': True,
            'question_num': session['question_num'],
            'correct_color': session['current_correct'],
            'options': session['options'],
            'disabled_until': session['disabled_until']
        }

def get_options(correct):
    options = [correct]
    while len(options) < 4:
        opt = random.choice(COLORS)
        if opt not in options:
            options.append(opt)
    random.shuffle(options)
    return options

@app.route('/restart', methods=['POST'])
def restart():
    session.clear()
    init_session()
    return jsonify(get_current_state())

if __name__ == '__main__':
    app.run(debug=True)