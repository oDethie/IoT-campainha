import machine
import network
import urequests
import time
from machine import Pin

WIFI_SSID = "DethiCasa"
WIFI_PASSWORD = "A250156AA9"
SERVER_URL = "http://192.168.0.75:5000/api/toque"

botao = Pin(2, Pin.IN, Pin.PULL_UP)
led = Pin(2, Pin.OUT)

def conectar_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    if not wlan.isconnected():
        print('Conectando ao Wi-Fi...')
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        
        timeout = 0
        while not wlan.isconnected() and timeout < 20:
            print('.', end='')
            time.sleep(1)
            timeout += 1
        
        if wlan.isconnected():
            print('\nConectado ao Wi-Fi!')
            print('IP:', wlan.ifconfig()[0])
            return True
        else:
            print('\nFalha ao conectar ao Wi-Fi')
            return False
    else:
        print('Já conectado ao Wi-Fi')
        print('IP:', wlan.ifconfig()[0])
        return True

def enviar_notificacao():
    try:
        print('Campainha tocada! Enviando notificação...')
        
        led.value(0)
        time.sleep(0.1)
        led.value(1)
        
        response = urequests.post(SERVER_URL, 
                                  headers={'Content-Type': 'application/json'},
                                  json={'evento': 'campainha_tocada'})
        
        if response.status_code == 200:
            print('Notificação enviada com sucesso!')
        else:
            print('Erro ao enviar notificação:', response.status_code)
        
        response.close()
        
    except Exception as e:
        print('Erro ao enviar notificação:', e)

def main():
    print('=== Campainha Inteligente ESP8266 ===')
    
    if not conectar_wifi():
        print('Reiniciando em 10 segundos...')
        time.sleep(10)
        machine.reset()
    
    print('Sistema pronto! Aguardando toque da campainha...')
    
    botao_anterior = 1
    
    while True:
        botao_atual = botao.value()
        
        if botao_anterior == 1 and botao_atual == 0:
            enviar_notificacao()
            time.sleep(0.5)
        
        botao_anterior = botao_atual
        time.sleep(0.1)

if __name__ == '__main__':
    main()
