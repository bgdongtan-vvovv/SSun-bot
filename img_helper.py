import requests
import os
import hashlib
from datetime import datetime

SAVE_DIR = '/opt/bitnami/apache/htdocs/data/file/humor'
WEB_PATH = '/data/file/humor'
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Referer': 'https://bbs.ruliweb.com/'
}

def download_image(img_url, referer=None):
    try:
        if not img_url:
            return None
        if img_url.startswith('//'):
            img_url = 'https:' + img_url
        ext = img_url.split('.')[-1].split('?')[0]
        if ext not in ['jpg','jpeg','png','gif','webp']:
            ext = 'jpg'
        filename = hashlib.md5(img_url.encode()).hexdigest() + '.' + ext
        filepath = os.path.join(SAVE_DIR, filename)
        if os.path.exists(filepath):
            return WEB_PATH + '/' + filename
        headers = dict(HEADERS)
        if referer:
            headers['Referer'] = referer
        elif 'bobaedream' in img_url:
            headers['Referer'] = 'https://www.bobaedream.co.kr/'
        elif 'ruliweb' in img_url:
            headers['Referer'] = 'https://bbs.ruliweb.com/'
        res = requests.get(img_url, timeout=10, headers=headers)
        if res.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(res.content)
            return WEB_PATH + '/' + filename
    except Exception as e:
        print(f"이미지 다운로드 오류: {e}")
    return None
