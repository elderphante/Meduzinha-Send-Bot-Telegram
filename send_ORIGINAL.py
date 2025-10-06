import time
import json
import os
from pyrogram import Client
from pyrogram.errors import PeerIdInvalid


SESSION_FILE = "user.session"
PYRO_SESSION_NAME = "user_pyro"

if os.path.exists(SESSION_FILE):
    with open(SESSION_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    api_id = int(data["api_id"])
    api_hash = data["api_hash"]
else:
    api_id = int(input("Digite seu api_id: "))
    api_hash = input("Digite seu api_hash: ")
    with open(SESSION_FILE, "w", encoding="utf-8") as f:
        json.dump({"api_id": api_id, "api_hash": api_hash}, f, indent=2)


source_chat = input("Digite o @ do bot pepeto, exemplo: @pepeto_picassudo: ").strip()
target_channel_input = input("Digite o ID do seu canal PUBLICO que receberá os cursos, exemplo -1005749071974: ").strip()
start_num = int(input("Digite o número inicial do curso (conforme o catálogo): ").strip())
end_num = int(input("Digite o número final: ").strip())
timeout_response = float(input("Tempo máximo para esperar resposta (segundos) [padrão 10]: ").strip() or 10)


app = Client(PYRO_SESSION_NAME, api_id=api_id, api_hash=api_hash)
app.start()
tg = app


try:
    target_chat = tg.get_chat(target_channel_input).id
except PeerIdInvalid:
    print("Erro: Canal ou ID inválido. Verifique se você é membro e se digitou corretamente.")
    tg.stop()
    exit()


def send_file(func, message):
    try:
        func(message, target_chat)
    except PeerIdInvalid:
        # tenta resolver novamente
        chat = tg.get_chat(target_channel_input)
        func(message, chat.id)

def foward_photo(message, destination_chat):
    if not message.photo: return
    photo_id = message.photo.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_photo(chat_id=destination_chat, photo=photo_id, caption=caption)

def foward_document(message, destination_chat):
    if not message.document: return
    doc_id = message.document.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_document(chat_id=destination_chat, document=doc_id, caption=caption, disable_notification=True)

def foward_video(message, destination_chat):
    if not message.video: return
    vid_id = message.video.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_video(chat_id=destination_chat, video=vid_id, caption=caption, disable_notification=True)

def foward_audio(message, destination_chat):
    if not message.audio: return
    audio_id = message.audio.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_audio(chat_id=destination_chat, audio=audio_id, caption=caption, disable_notification=True)

def foward_voice(message, destination_chat):
    if not message.voice: return
    voice_id = message.voice.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_voice(chat_id=destination_chat, voice=voice_id, caption=caption, disable_notification=True)

def foward_animation(message, destination_chat):
    if not message.animation: return
    anim_id = message.animation.file_id
    caption = message.caption.markdown if message.caption else None
    tg.send_animation(chat_id=destination_chat, animation=anim_id, caption=caption, disable_notification=True)

def foward_video_note(message, destination_chat):
    if not message.video_note: return
    vid_note_id = message.video_note.file_id
    tg.send_video_note(chat_id=destination_chat, video_note=vid_note_id, disable_notification=True)

def foward_sticker(message, destination_chat):
    if not message.sticker: return
    sticker_id = message.sticker.file_id
    tg.send_sticker(chat_id=destination_chat, sticker=sticker_id)


def get_sender(message):
    if message.document: return foward_document
    if message.photo: return foward_photo
    if message.video: return foward_video
    if message.audio: return foward_audio
    if message.voice: return foward_voice
    if message.animation: return foward_animation
    if message.video_note: return foward_video_note
    if message.sticker: return foward_sticker  # opcional
    return None


for num in range(start_num, end_num + 1):
    sent_msg = tg.send_message(source_chat, str(num))
    print(f"{num} >> {source_chat}")

    start_time = time.time()
    forwarded = False
    last_checked_id = sent_msg.id

    while not forwarded and (time.time() - start_time) < timeout_response:
        messages = list(tg.get_chat_history(source_chat, limit=10))
        for m in reversed(messages):
            if m.id > last_checked_id and m.from_user and m.from_user.is_bot:
                func = get_sender(m)
                if func:
                    send_file(func, m)  # usa função segura
                    print(f"{num} << {target_channel_input}\n")
                    forwarded = True
                    break
        if not forwarded:
            time.sleep(0.5)

    if not forwarded:
        print(f"Nenhuma resposta de arquivo do bot para {num} dentro de {timeout_response} segundos.")

    # 🔹 Aguarda 1 segundo antes de enviar o próximo número
    time.sleep(1)

print("Concluído.")
tg.stop()
