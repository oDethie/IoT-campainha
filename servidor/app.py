from flask import Flask, render_template, request, jsonify
import sqlite3
from datetime import datetime
import threading
import requests

app = Flask(__name__)

DATABASE = 'campainha.db'
PUSHBULLET_TOKEN = "o.MMzwAojbYc5XENwqn5gyc0auYbW4da18"
TELEGRAM_BOT_TOKEN = "8544210725:AAGJ35JglB6qzEqAaZvfSN9kqRBcHaRcjkM"
TELEGRAM_CHAT_ID = "6356697354"

def init_db():
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_hora TEXT NOT NULL,
            timestamp INTEGER NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def enviar_notificacao_pushbullet(titulo, mensagem):
    if PUSHBULLET_TOKEN == "SEU_TOKEN_PUSHBULLET_AQUI":
        print("Configure o token do Pushbullet para receber notificações!")
        return False
    
    try:
        url = 'https://api.pushbullet.com/v2/pushes'
        headers = {
            'Access-Token': PUSHBULLET_TOKEN,
            'Content-Type': 'application/json'
        }
        data = {
            'type': 'note',
            'title': titulo,
            'body': mensagem
        }
        
        response = requests.post(url, headers=headers, json=data)
        
        if response.status_code == 200:
            print("Notificação push enviada com sucesso!")
            return True
        else:
            print(f"Erro ao enviar notificação: {response.status_code}")
            return False
    
    except Exception as e:
        print(f"Erro ao enviar notificação: {e}")
        return False

def enviar_notificacao_telegram(mensagem):
    if TELEGRAM_BOT_TOKEN == "SEU_TOKEN_DO_BOT_AQUI" or TELEGRAM_CHAT_ID == "SEU_CHAT_ID_AQUI":
        print("Configure o token e chat_id do Telegram para receber notificações!")
        return False
    
    try:
        url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage'
        data = {
            'chat_id': TELEGRAM_CHAT_ID,
            'text': mensagem,
            'parse_mode': 'HTML'
        }
        
        response = requests.post(url, json=data)
        
        if response.status_code == 200:
            print("Notificação do Telegram enviada com sucesso!")
            return True
        else:
            print(f"Erro ao enviar notificação do Telegram: {response.status_code}")
            print(f"  Resposta: {response.text}")
            return False
    
    except Exception as e:
        print(f"Erro ao enviar notificação do Telegram: {e}")
        return False

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/toque', methods=['POST'])
def registrar_toque():
    try:
        data_hora = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        timestamp = int(datetime.now().timestamp())
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO historico (data_hora, timestamp) VALUES (?, ?)',
                      (data_hora, timestamp))
        conn.commit()
        conn.close()
        
        threading.Thread(target=enviar_notificacao_pushbullet, 
                        args=("Campainha Tocou!", 
                              f"Alguém tocou a campainha às {data_hora}")).start()
        
        threading.Thread(target=enviar_notificacao_telegram,
                        args=(f"<b>Campainha Tocou!</b>\n\nAlguém tocou a campainha às {data_hora}",)).start()
        
        print(f"Campainha tocada em {data_hora}")
        
        return jsonify({
            'status': 'success',
            'mensagem': 'Toque registrado com sucesso!',
            'data_hora': data_hora
        }), 200
    
    except Exception as e:
        print(f"Erro ao registrar toque: {e}")
        return jsonify({
            'status': 'error',
            'mensagem': str(e)
        }), 500

@app.route('/api/historico', methods=['GET'])
def obter_historico():
    try:
        limite = request.args.get('limite', 50, type=int)
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM historico ORDER BY id DESC LIMIT ?', (limite,))
        registros = cursor.fetchall()
        conn.close()
        
        historico = []
        for registro in registros:
            historico.append({
                'id': registro['id'],
                'data_hora': registro['data_hora'],
                'timestamp': registro['timestamp']
            })
        
        return jsonify({
            'status': 'success',
            'total': len(historico),
            'historico': historico
        }), 200
    
    except Exception as e:
        print(f"Erro ao obter histórico: {e}")
        return jsonify({
            'status': 'error',
            'mensagem': str(e)
        }), 500

@app.route('/api/limpar-historico', methods=['POST'])
def limpar_historico():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM historico')
        conn.commit()
        conn.close()
        
        return jsonify({
            'status': 'success',
            'mensagem': 'Histórico limpo com sucesso!'
        }), 200
    
    except Exception as e:
        print(f"Erro ao limpar histórico: {e}")
        return jsonify({
            'status': 'error',
            'mensagem': str(e)
        }), 500

@app.route('/api/telegram/obter-chat-id', methods=['GET'])
def obter_chat_id():
    if TELEGRAM_BOT_TOKEN == "SEU_TOKEN_DO_BOT_AQUI":
        return jsonify({
            'status': 'error',
            'mensagem': 'Configure o token do bot do Telegram primeiro!'
        }), 400
    
    try:
        url = f'https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getUpdates'
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            
            if data['result']:
                chat_id = data['result'][-1]['message']['chat']['id']
                username = data['result'][-1]['message']['chat'].get('username', 'N/A')
                first_name = data['result'][-1]['message']['chat'].get('first_name', 'N/A')
                
                return jsonify({
                    'status': 'success',
                    'chat_id': chat_id,
                    'username': username,
                    'first_name': first_name,
                    'mensagem': f'Seu chat_id é: {chat_id}'
                }), 200
            else:
                return jsonify({
                    'status': 'error',
                    'mensagem': 'Nenhuma mensagem encontrada. Envie /start para o bot primeiro!'
                }), 404
        else:
            return jsonify({
                'status': 'error',
                'mensagem': f'Erro ao consultar API do Telegram: {response.status_code}'
            }), 500
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'mensagem': str(e)
        }), 500

@app.route('/api/testar-notificacao', methods=['POST'])
def testar_notificacao():
    sucesso_pushbullet = enviar_notificacao_pushbullet(
        "Teste de Notificação",
        "Esta é uma notificação de teste da sua campainha inteligente!"
    )
    
    sucesso_telegram = enviar_notificacao_telegram(
        "<b>Teste de Notificação</b>\n\nEsta é uma notificação de teste da sua campainha inteligente!"
    )
    
    if sucesso_pushbullet or sucesso_telegram:
        return jsonify({
            'status': 'success',
            'mensagem': 'Notificação de teste enviada!',
            'pushbullet': sucesso_pushbullet,
            'telegram': sucesso_telegram
        }), 200
    else:
        return jsonify({
            'status': 'error',
            'mensagem': 'Falha ao enviar notificações. Verifique as configurações.'
        }), 500

if __name__ == '__main__':
    print("=== Servidor da Campainha Inteligente ===")
    print("Inicializando banco de dados...")
    init_db()
    print("Banco de dados pronto!")
    print("\nServidor rodando em: http://localhost:5000")
    print("Pressione Ctrl+C para parar o servidor\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
