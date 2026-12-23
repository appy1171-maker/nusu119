#!/usr/bin/env python3
"""인스타 카드뉴스(캐러셀) 게시 — 문의 댓글 없음(정보성 글 전용).
python3 publish_instagram_nc.py <날짜폴더> <이미지 공개주소 앞부분> [--dry]
카드는 폴더 안 card*.jpg 를 이름순으로 사용(최대 10장), 설명글은 인스타_설명.txt
"""
import sys, os, json, time, glob, urllib.request, urllib.parse, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://graph.facebook.com/v21.0"

def load_env():
    env = {}
    for line in open(os.path.join(HERE, "api_토큰.txt"), encoding="utf-8"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip().strip('"')
    return env

def call(method, path, token, **params):
    params["access_token"] = token
    url = f"{API}/{path}"
    if method == "POST":
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode())
    else:
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"API 오류 {path}: {e.read().decode().replace(token, '[TOKEN]')}")

def wait_ready(cid, token):
    for _ in range(100):
        st = call("GET", cid, token, fields="status_code")
        if st.get("status_code") == "FINISHED":
            return
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise SystemExit(f"컨테이너 {cid} 실패: {st}")
        time.sleep(3)
    raise SystemExit(f"컨테이너 {cid} 시간 초과")

def main():
    folder, base = sys.argv[1], sys.argv[2].rstrip("/")
    dry = "--dry" in sys.argv
    env = load_env()
    token, uid = env["INSTAGRAM_TOKEN"], env["IG_USER_ID"]
    cards = sorted(glob.glob(os.path.join(HERE, folder, "card*.jpg")))[:10]
    caption = open(os.path.join(HERE, folder, "인스타_설명.txt"), encoding="utf-8").read().strip()
    print(f"카드 {len(cards)}장, 설명글 {len(caption)}자")
    if os.path.exists(os.path.join(HERE, folder, "reel.mp4")):
        print("릴스 게시 (reel.mp4)")
        if dry:
            return
        reel = call("POST", f"{uid}/media", token, media_type="REELS", video_url=f"{base}/reel.mp4",
                    caption=caption, thumb_offset="1500", share_to_feed="true")["id"]
        wait_ready(reel, token)
        finish(folder, uid, token, reel)
        return
    if dry:
        return
    kids = [call("POST", f"{uid}/media", token, image_url=f"{base}/{os.path.basename(c)}", is_carousel_item="true")["id"] for c in cards]
    for k in kids:
        wait_ready(k, token)
    parent = call("POST", f"{uid}/media", token, media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    wait_ready(parent, token)
    finish(folder, uid, token, parent)

def finish(folder, uid, token, creation_id):
    media = call("POST", f"{uid}/media_publish", token, creation_id=creation_id)["id"]
    print("게시 완료, media_id =", media)
    # 쓰레드 체인을 올린 뒤 이 게시물에 쓰레드 링크 댓글을 달기 위해 저장
    json.dump({"media_id": media}, open(os.path.join(HERE, folder, "ig_media.json"), "w"))
    time.sleep(3)
    print(json.dumps(call("GET", media, token, fields="permalink,media_type,timestamp"), ensure_ascii=False))

main()
