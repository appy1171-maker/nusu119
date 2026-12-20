#!/usr/bin/env python3
"""쓰레드 연결 글(첫 글 + 이어지는 답글 체인) 게시 — 문의 답글 없음.
python3 publish_thread_chain.py <날짜폴더> [--dry]
폴더 안 쓰레드_체인.json = {"topic_tag": "누수", "image_url": "(선택) 첫 글에 붙일 질문 사진 주소", "posts": ["첫 글(후킹, 번호 쓰지 않음)", "두 번째 글", ...]}
image_url 이 있으면 첫 글에 사진을 붙인다(사진 실패 시 글자만 올림).
각 글은 직전 글에 답글로 이어 붙는다. 중간에 실패하면 폴더의 thread_progress.json 에 올라간 id가 남고,
다시 실행하면 이어서 올린다(이미 올라간 글은 건너뜀).
"""
import sys, os, json, time, urllib.request, urllib.parse, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__))
API = "https://graph.threads.net/v1.0"

def load_env():
    env = {}
    for line in open(os.path.join(HERE, "api_토큰.txt"), encoding="utf-8"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            env[k] = v.strip().strip('"')
    return env

def call(method, path, token, **params):
    params["access_token"] = token
    if method == "POST":
        req = urllib.request.Request(f"{API}/{path}", data=urllib.parse.urlencode(params).encode())
    else:
        req = urllib.request.Request(f"{API}/{path}?" + urllib.parse.urlencode(params))
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise SystemExit(f"API 오류 {path}: {e.read().decode().replace(token, '[TOKEN]')}")

def wait_ready(cid, token):
    for _ in range(30):
        st = call("GET", cid, token, fields="status,error_message").get("status")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"컨테이너 {cid} 실패: {st}")
        time.sleep(2)
    raise SystemExit(f"컨테이너 {cid} 시간 초과")

def main():
    folder = sys.argv[1]
    dry = "--dry" in sys.argv
    spec = json.load(open(os.path.join(HERE, folder, "쓰레드_체인.json"), encoding="utf-8"))
    posts, tag = spec["posts"], spec.get("topic_tag")
    for i, t in enumerate(posts, 1):
        if len(t) > 500:
            raise SystemExit(f"{i}번째 글이 {len(t)}자(500자 초과)")
    print(f"글 {len(posts)}개, 글자수 {[len(t) for t in posts]}, 주제 {tag}")
    if dry:
        return
    env = load_env()
    token, uid = env["THREADS_TOKEN"], env["THREADS_USER_ID"]
    prog_path = os.path.join(HERE, folder, "thread_progress.json")
    ids = json.load(open(prog_path)) if os.path.exists(prog_path) else []
    img = spec.get("image_url")
    for i in range(len(ids), len(posts)):
        p = dict(media_type="TEXT", text=posts[i])
        if i == 0 and tag:
            p["topic_tag"] = tag
        if i > 0:
            p["reply_to_id"] = ids[-1]
        cid = None
        if i == 0 and img:
            try:
                q = dict(p); q["media_type"] = "IMAGE"; q["image_url"] = img
                cid = call("POST", f"{uid}/threads", token, **q)["id"]
                wait_ready(cid, token)
            except SystemExit as e:
                print("사진 첨부 실패, 글자만 올립니다:", e)
                cid = None
        if cid is None:
            cid = call("POST", f"{uid}/threads", token, **p)["id"]
            wait_ready(cid, token)
        time.sleep(1)
        pid = call("POST", f"{uid}/threads_publish", token, creation_id=cid)["id"]
        ids.append(pid)
        json.dump(ids, open(prog_path, "w"))
        print(f"{i+1}/{len(posts)} 게시 완료 id={pid}")
        time.sleep(4)
    first = call("GET", ids[0], token, fields="permalink,timestamp")
    print(json.dumps(first, ensure_ascii=False))
    ig_link_comment(folder, env, first.get("permalink"))

def ig_link_comment(folder, env, link):
    """같은 폴더의 인스타 게시물(ig_media.json)에 쓰레드 링크 댓글을 한 번만 단다. 실패해도 쓰레드 게시는 그대로 둔다."""
    media_path = os.path.join(HERE, folder, "ig_media.json")
    done_path = os.path.join(HERE, folder, "ig_comment.json")
    if not link or not os.path.exists(media_path) or os.path.exists(done_path):
        return
    media = json.load(open(media_path))["media_id"]
    token = env["INSTAGRAM_TOKEN"]
    msg = f"더 자세한 내용은 쓰레드에 정리해 뒀어요\n{link}"
    req = urllib.request.Request(f"https://graph.facebook.com/v21.0/{media}/comments",
                                 data=urllib.parse.urlencode({"message": msg, "access_token": token}).encode())
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            cid = json.load(r).get("id")
        json.dump({"comment_id": cid, "link": link}, open(done_path, "w"))
        print("인스타 쓰레드 링크 댓글 완료 id =", cid)
    except Exception as e:
        body = e.read().decode() if hasattr(e, "read") else str(e)
        print("인스타 링크 댓글 실패(쓰레드 게시는 완료):", body.replace(token, "[TOKEN]"))

main()
