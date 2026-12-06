"""Persistent, local per-song chats. Audio and screenshots are not stored."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import threading
import uuid

_lock=threading.RLock()


def _path():
    return Path(os.environ.get('LOCALAPPDATA', Path.home())) / 'MannFLAI' / 'chats.json'


def _load():
    try: data=json.loads(_path().read_text(encoding='utf-8'))
    except FileNotFoundError: return []
    if not isinstance(data,list): raise ValueError('Chat history file is invalid')
    return data


def _write(data):
    path=_path()
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    os.replace(temp,path)


def list_chats():
    with _lock:
        return [{k:c[k] for k in ('id','title','updated_at')} for c in reversed(_load())]


def create_chat(title):
    if not isinstance(title,str) or not title.strip() or len(title.strip())>80:
        raise ValueError('Chat name must have 1–80 characters')
    now=datetime.now(timezone.utc).isoformat()
    chat={'id':uuid.uuid4().hex,'title':title.strip(),'updated_at':now,'messages':[]}
    with _lock:
        data=_load()
        if len(data)>=200: raise ValueError('Chat limit reached')
        data.append(chat); _write(data)
    return chat


def get_chat(chat_id):
    with _lock: return next((c for c in _load() if c.get('id')==chat_id),None)


def add_exchange(chat_id, question, reply, attachments):
    with _lock:
        data=_load()
        chat=next((c for c in data if c.get('id')==chat_id),None)
        if chat is None: raise ValueError('Chat not found')
        if len(chat['messages'])+2 > 500: raise ValueError('This chat has reached its message limit')
        chat['messages'].extend([{'role':'user','content':question,'attachments':attachments},
                                 {'role':'assistant','content':reply}])
        chat['updated_at']=datetime.now(timezone.utc).isoformat()
        _write(data)
        return chat



def delete_chat(chat_id):
    """Delete one chat; return False for a missing ID."""
    if not isinstance(chat_id, str) or len(chat_id) != 32 or any(c not in '0123456789abcdef' for c in chat_id):
        raise ValueError('Invalid chat ID')
    with _lock:
        data = _load()
        remaining = [chat for chat in data if chat.get('id') != chat_id]
        if len(remaining) == len(data):
            return False
        _write(remaining)
        return True
