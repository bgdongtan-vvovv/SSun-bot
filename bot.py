import anthropic
import mysql.connector
import random
import time
import schedule
import os
import requests
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from datetime import datetime
from img_helper import download_image

load_dotenv('/opt/bitnami/apache/htdocs/bot/.env')

client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))

DB_CONFIG = {
    'host': '127.0.0.1',
    'user': 'root',
    'password': 'fk0quOFR@On2',
    'database': 'gnuboard',
    'charset': 'utf8mb4'
}

ACCOUNTS = ['c001','c002','c003','c004','c005','c006','c007','c008','c009','c010']
ADMIN_ID = 'admin'
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

FREE_PROMPTS = [
    "슬롯머신 게임 후기를 짧고 캐주얼하게 써줘. 이긴 경험이나 진 경험, 감정 표현 포함. 제목 1줄, 본문 2~4줄. 존댓말로.",
    "온라인 슬롯 게임하다가 잠깐 쉬러 나온 느낌의 짧은 글 써줘. 제목 1줄, 본문 1~3줄. 존댓말로.",
    "슬롯 게임에서 대박났거나 망했을 때 감정 표현하는 짧은 글 써줘. 제목 1줄, 본문 2~3줄. 존댓말로.",
    "슬롯 게임 근황 공유하는 짧은 글 써줘. ㅋㅋ나 ㅠㅠ 같은 이모티콘 포함. 제목 1줄, 본문 2~3줄. 존댓말로.",
]

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def get_member_nick(cursor, mb_id):
    cursor.execute("SELECT mb_nick FROM g5_member WHERE mb_id = %s", (mb_id,))
    row = cursor.fetchone()
    return row[0] if row else mb_id

def post_article(bo_table, subject, content, mb_id):
    db = get_db()
    cursor = db.cursor()
    try:
        mb_nick = get_member_nick(cursor, mb_id)
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        sql = f"""
            INSERT INTO g5_write_{bo_table}
            (wr_num, wr_reply, wr_parent, wr_is_comment, wr_comment, wr_comment_reply,
             ca_name, wr_option, wr_subject, wr_content, wr_seo_title,
             wr_link1, wr_link2, wr_link1_hit, wr_link2_hit, wr_hit, wr_good, wr_nogood,
             mb_id, wr_password, wr_name, wr_email, wr_homepage,
             wr_datetime, wr_file, wr_last, wr_ip,
             wr_facebook_user, wr_twitter_user,
             wr_1, wr_2, wr_3, wr_4, wr_5,
             wr_6, wr_7, wr_8, wr_9, wr_10,
             as_tag, as_thumb)
            VALUES (
                (SELECT IFNULL(MIN(wr_num), 0) - 1 FROM g5_write_{bo_table} t),
                '', 0, 0, 0, '',
                '', 'html1', %s, %s, '',
                '', '', 0, 0, 0, 0, 0,
                %s, '', %s, '', '',
                %s, 0, %s, '127.0.0.1',
                '', '',
                '', '', '', '', '',
                '', '', '', '', '',
                '', ''
            )
        """
        cursor.execute(sql, (subject, content, mb_id, mb_nick, now, now))
        wr_id = cursor.lastrowid
        cursor.execute(f"UPDATE g5_write_{bo_table} SET wr_parent = %s WHERE wr_id = %s", (wr_id, wr_id))
        if bo_table != 'free':

            cursor.execute("INSERT INTO g5_board_new (bo_table, wr_id, mb_id, bn_datetime) VALUES (%s, %s, %s, %s)", (bo_table, wr_id, mb_id, now))
        db.commit()
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 등록완료 - {bo_table} / {mb_nick} / {subject}")
        return True
    except Exception as e:
        print(f"오류: {e}")
        db.rollback()
        return False
    finally:
        cursor.close()
        db.close()

def save_to_queue(bo_table, subject, content, source_url, recomd, source_site=""):
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute("SELECT id FROM bot_queue WHERE source_url = %s", (source_url,))
        if cursor.fetchone():
            return False
        cursor.execute("""
            INSERT INTO bot_queue (bo_table, subject, content, source_url, recomd, source_site)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (bo_table, subject, content, source_url, recomd, source_site))
        db.commit()
        print(f"대기열 저장: {subject[:40]}")
        return True
    except Exception as e:
        print(f"대기열 오류: {e}")
        return False
    finally:
        cursor.close()
        db.close()

def generate_post(prompt):
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt + "\n\n반드시 아래 형식으로만 답해줘:\n제목: (제목내용)\n본문: (본문내용)"}]
    )
    text = message.content[0].text.strip()
    subject, content = "", ""
    for line in text.split('\n'):
        line = line.strip()
        if line.startswith('제목:'):
            subject = line[3:].strip()
        elif line.startswith('본문:'):
            content = line[3:].strip()
    return subject, content









def scrape_bobaedream_humor():

    posts = []

    try:

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page()

            page.set_extra_http_headers({'User-Agent': HEADERS['User-Agent']})

            page.goto('https://www.bobaedream.co.kr/list?code=humor&s_cate=&bmode=list&type=B', timeout=30000)

            time.sleep(2)

            soup = BeautifulSoup(page.content(), 'lxml')

            links = soup.select('a.bsubject')

            skip_keywords = ['운영 규정', '이벤트', '공지', '안내']

            for a in links[:20]:

                if any(kw in a.get_text(strip=True) for kw in skip_keywords):

                    continue

                href = a.get('href','')

                if not href.startswith('http'):

                    href = 'https://www.bobaedream.co.kr' + href

                posts.append({'title': a.get_text(strip=True), 'link': href, 'recomd': 0, 'imgs': []})

            for post in posts[:10]:

                try:

                    page.goto(post['link'], timeout=30000)

                    time.sleep(2)

                    detail = BeautifulSoup(page.content(), 'lxml')

                    imgs = detail.select('div.con_wrap img, div.bodyCont img, #bodyCont img')

                    img_urls = []

                    for img in imgs:

                        src = img.get('data-src') or img.get('src', '')

                        if src.startswith('http'):

                            img_urls.append(src)

                    post['imgs'] = img_urls

                except:

                    pass

            browser.close()

    except Exception as e:

        print(f"보배드림 오류: {e}")

    return posts





def scrape_arcalive_humor():
    posts = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({'User-Agent': HEADERS['User-Agent']})
            page.goto('https://arca.live/b/humor?sort=recommend', timeout=30000)
            time.sleep(3)
            soup = BeautifulSoup(page.content(), 'lxml')
            seen = set()
            for item in soup.select('div.vrow-inner, div.list-title'):
                a = item.select_one('a.title, a.vrow-link')
                if not a:
                    continue
                href = a.get('href','')
                title = a.get_text(strip=True)
                if not href or not title or len(title) < 3:
                    continue
                import re as re2
                if not re2.search(r'/b/humor/[0-9]+', href):
                    continue
                if href in seen:
                    continue
                seen.add(href)
                if not href.startswith('http'):
                    href = 'https://arca.live' + href
                posts.append({'title': title, 'link': href, 'recomd': 0, 'imgs': []})
            for post in posts[:10]:
                try:
                    page.goto(post['link'], timeout=30000)
                    time.sleep(2)
                    detail = BeautifulSoup(page.content(), 'lxml')
                    imgs = detail.select('div.article-content img')
                    img_urls = []
                    for img in imgs:
                        src = img.get('data-src') or img.get('src', '')
                        if src.startswith('http'):
                            img_urls.append(src)
                    post['imgs'] = img_urls
                except:
                    pass
            browser.close()
    except Exception as e:
        print(f"아카라이브 오류: {e}")
    return posts



def scrape_todayhumor():
    posts = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers({'User-Agent': HEADERS['User-Agent']})
            page.goto('https://www.todayhumor.co.kr/board/list.php?table=bestofbest', timeout=30000)
            time.sleep(2)
            soup = BeautifulSoup(page.content(), 'lxml')
            for a in soup.select('a.subjectLink'):
                href = a.get('href','')
                title = a.get_text(strip=True)
                if not href or not title or len(title) < 3:
                    continue
                if not href.startswith('http'):
                    href = 'https://www.todayhumor.co.kr/board/' + href
                posts.append({'title': title, 'link': href, 'recomd': 0, 'imgs': []})
            for post in posts[:10]:
                try:
                    page.goto(post['link'], timeout=30000)
                    time.sleep(2)
                    detail = BeautifulSoup(page.content(), 'lxml')
                    imgs = detail.select('div.viewContent img, #viewContent img')
                    img_urls = []
                    for img in imgs:
                        src = img.get('data-src') or img.get('src', '')
                        if src.startswith('http'):
                            img_urls.append(src)
                    post['imgs'] = img_urls
                except:
                    pass
            browser.close()
    except Exception as e:
        print(f"오늘의유머 오류: {e}")
    return posts



def scrape_mlbpark():

    posts = []

    try:

        with sync_playwright() as p:

            browser = p.chromium.launch(headless=True)

            page = browser.new_page()

            page.set_extra_http_headers({'User-Agent': HEADERS['User-Agent']})

            page.goto('https://mlbpark.donga.com/mp/b.php?b=bullpen&query=&page=1&sort=3', timeout=30000)

            time.sleep(2)

            soup = BeautifulSoup(page.content(), 'lxml')

            for a in soup.select('a.tit'):

                href = a.get('href','')

                if not href.startswith('http'):

                    href = 'https://mlbpark.donga.com' + href

                title = a.get_text(strip=True)

                if not title:

                    continue

                posts.append({'title': title, 'link': href, 'recomd': 0, 'imgs': []})

            for post in posts[:10]:

                try:

                    page.goto(post['link'], timeout=30000)

                    time.sleep(2)

                    detail = BeautifulSoup(page.content(), 'lxml')

                    imgs = detail.select('div.bbs-content img, .article-content img')

                    img_urls = []

                    for img in imgs:

                        src = img.get('data-src') or img.get('src', '')

                        if src.startswith('http'):

                            img_urls.append(src)

                    post['imgs'] = img_urls

                except:

                    pass

            browser.close()

    except Exception as e:

        print(f"엠엘비파크 오류: {e}")

    return posts



def scrape_ruliweb_best():
    posts = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_extra_http_headers(HEADERS)
            page.goto('https://bbs.ruliweb.com/community/board/300143?view_best=1', timeout=30000)
            time.sleep(3)
            soup = BeautifulSoup(page.content(), 'lxml')

            for row in soup.select('tr.table_body'):
                if 'notice' in row.get('class', []):
                    continue
                a = row.select_one('a.subject_link')
                recomd = row.select_one('td.recomd')
                if not a:
                    continue
                posts.append({
                    'title': a.get_text(strip=True),
                    'link': a.get('href', ''),
                    'recomd': int(recomd.get_text(strip=True) or 0) if recomd else 0,
                    'imgs': []
                })

            posts.sort(key=lambda x: x['recomd'], reverse=True)

            for post in posts[:15]:
                try:
                    page.goto(post['link'], timeout=30000)
                    time.sleep(2)
                    detail = BeautifulSoup(page.content(), 'lxml')
                    imgs = detail.select('div.view_content img, div.content img')

                    img_urls = []

                    for img in imgs:

                        src = img.get('data-src') or img.get('data-lazy-src') or img.get('src', '')

                        if src.startswith('http'):

                            img_urls.append(src)

                    post['imgs'] = img_urls
                except:
                    pass

            browser.close()
    except Exception as e:
        print(f"루리웹 스크래핑 오류: {e}")
    return posts

def post_free_one():
    mb_id = random.choice(ACCOUNTS)
    prompt = random.choice(FREE_PROMPTS)
    subject, content = generate_post(prompt)
    if subject and content:
        post_article('free', subject, content, mb_id)

def collect_humor():

    db = get_db()

    cursor = db.cursor()

    cursor.execute("DELETE FROM bot_queue WHERE status='pending'")

    cursor.execute("DELETE FROM bot_queue WHERE status='posted' AND created_at < NOW() - INTERVAL 1 DAY")

    db.commit()

    cursor.close()

    db.close()

    print("이전 미발행 글 초기화 완료")

    print("유머 글 수집 시작 → 관리자 승인 대기열에 저장")



    scrapers = [

        ('루리웹', scrape_ruliweb_best),

        ('보배드림', scrape_bobaedream_humor),

        ('아카라이브', scrape_arcalive_humor),

        ('오늘의유머', scrape_todayhumor),


    ]

    saved = 0

    for name, scraper in scrapers:

        try:

            print(f"{name} 수집 중...")

            posts = scraper()

            posts = sorted(posts, key=lambda x: x['recomd'], reverse=True)[:10]

            print(f"{name}: {len(posts)}개 수집")

            for post in posts:

                content = ''

                for img_url in post['imgs'][:3]:

                    local_img = download_image(img_url)

                    if local_img:

                        content += f'<img src="{local_img}" style="max-width:100%"><br>'

                content += '<br>'

                if save_to_queue('humor', post['title'], content, post['link'], post['recomd'], name):

                    saved += 1

        except Exception as e:

            print(f"{name} 오류: {e}")

    print(f"대기열 저장 완료: {saved}개 → hunters001.com/bot/admin.php 에서 확인하세요")




def post_scheduled():
    try:
        db = get_db()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM bot_schedule WHERE status='waiting' AND publish_at <= NOW()")
        rows = cursor.fetchall()
        for row in rows:
            bo_table = row['bo_table']
            mb_id = row['mb_id']
            subject = row['subject']
            content = row['content']
            img_html = f'<img src="{row["img_url"]}">' if row['img_url'] else ''
            full_content = f'{img_html}{content}' if img_html else content
            c2 = db.cursor(dictionary=True)
            c2.execute('SELECT mb_nick FROM g5_member WHERE mb_id=%s', (mb_id,))
            nick_row = c2.fetchone()
            mb_nick = nick_row['mb_nick'] if nick_row else mb_id
            c2.execute(f"SELECT IFNULL(MIN(wr_num),0)-1 as next_num FROM g5_write_{bo_table}")
            next_num = c2.fetchone()['next_num']
            c2.execute(f"""INSERT INTO g5_write_{bo_table}
                (wr_num,wr_reply,wr_parent,wr_is_comment,wr_comment,wr_comment_reply,
                 ca_name,wr_option,wr_subject,wr_content,wr_seo_title,
                 wr_link1,wr_link2,wr_link1_hit,wr_link2_hit,wr_hit,wr_good,wr_nogood,
                 mb_id,wr_password,wr_name,wr_email,wr_homepage,
                 wr_datetime,wr_file,wr_last,wr_ip,
                 wr_facebook_user,wr_twitter_user,
                 wr_1,wr_2,wr_3,wr_4,wr_5,wr_6,wr_7,wr_8,wr_9,wr_10,as_tag,as_thumb)
                VALUES(%s,'','0','0','0','','','html1',%s,%s,'','',
                       '',0,0,0,0,0,%s,'',%s,'','',NOW(),0,NOW(),'127.0.0.1',
                       '','','','','','','','','','','','','',%s)""",
                (next_num, subject, full_content, mb_id, mb_nick, row['img_url'] or ''))
            wr_id = c2.lastrowid
            c2.execute(f"UPDATE g5_write_{bo_table} SET wr_parent=%s WHERE wr_id=%s", (wr_id, wr_id))
            if bo_table != 'free':

                c2.execute("INSERT INTO g5_board_new (bo_table,wr_id,mb_id,bn_datetime) VALUES (%s,%s,%s,NOW())", (bo_table, wr_id, mb_id))
            c2.execute("UPDATE bot_schedule SET status='posted', posted_at=NOW() WHERE id=%s", (row['id'],))
            db.commit()
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f"[{now}] 스케줄 발행 - {bo_table} / {mb_id} / {subject}")
        cursor.close()
        db.close()
    except Exception as e:
        print(f"스케줄 발행 오류: {e}")

if __name__ == '__main__':
    schedule.every().day.at("09:00").do(collect_humor)
    schedule.every(1).minutes.do(post_scheduled)

    print("봇 시작! 스케줄:")
    print("자유게시판 - 매시간 1개 (24개/일)")
    print("유머게시판 - 08:00 수집 → admin.php에서 승인 후 발행")

    while True:
        schedule.run_pending()
        time.sleep(60)
