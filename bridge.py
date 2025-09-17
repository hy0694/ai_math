# bridge.py
# 관리자 권한 터미널에서 실행해야 Elevated 앱을 제어할 수 있습니다.
from flask import Flask, request, jsonify
from pywinauto.application import Application
from pywinauto import timings
from pywinauto.findwindows import ElementNotFoundError
import io, sys, os, time

APP_PATH = r"C:\개념톡 AI 수학\ai_run.exe"  # ← 본인 경로 확인
MAIN_TITLE_REGEX = r".*개념톡.*|.*AI.*"      # ← 메인 창 제목 패턴(느슨 매칭)

app = Flask(__name__)
g_app = None
g_dlg = None
g_backend = "uia"  # 필요시 "win32"로 교체해 테스트 가능

def _ensure_main_window(timeout=25):
    """메인 윈도우를 찾아 g_dlg에 세팅하고 반환"""
    global g_app, g_dlg
    if g_app is None:
        # 이미 떠있는 프로세스에 붙기 시도 (실패하면 나중에 start)
        try:
            g_app = Application(backend=g_backend).connect(path=APP_PATH)
        except Exception:
            pass

    if g_app is not None:
        try:
            g_dlg = g_app.window(title_re=MAIN_TITLE_REGEX, visible_only=True)
            g_dlg.wait("exists ready", timeout=timeout)
            return g_dlg
        except Exception:
            pass
    return None

def _start_or_attach():
    """앱 시작 또는 연결"""
    global g_app, g_dlg
    # 붙기 먼저 시도
    if _ensure_main_window(timeout=8):
        return True
    # 실행
    g_app = Application(backend=g_backend).start(f'"{APP_PATH}"')
    # 스플래시/로딩 고려해 약간 대기 후 메인창 찾기
    for _ in range(5):
        if _ensure_main_window(timeout=6):
            return True
        time.sleep(1)
    return False

def _find_control(spec: dict):
    """자식 컨트롤 탐색. spec 예: {"title":"로그인","control_type":"Button","auto_id":"btnLogin"}"""
    if g_dlg is None:
        raise RuntimeError("메인 윈도우 미연결 상태입니다. 먼저 /open 호출하세요.")
    kwargs = {}
    if "title" in spec and spec["title"]:
        kwargs["title"] = spec["title"]
    if "title_re" in spec and spec["title_re"]:
        kwargs["title_re"] = spec["title_re"]
    if "control_type" in spec and spec["control_type"]:
        kwargs["control_type"] = spec["control_type"]
    if "auto_id" in spec and spec["auto_id"]:
        kwargs["auto_id"] = spec["auto_id"]
    if not kwargs:
        raise ValueError("spec에 title/title_re/control_type/auto_id 중 최소 1개는 필요합니다.")
    ctrl = g_dlg.child_window(**kwargs)
    ctrl.wait("exists ready visible", timeout=15)
    return ctrl

@app.post("/open")
def open_app():
    try:
        ok = _start_or_attach()
        if not ok:
            return jsonify({"ok": False, "error": "메인 창을 찾지 못했습니다. MAIN_TITLE_REGEX를 조정해보세요."}), 500
        # 포커스
        g_dlg.set_focus()
        return jsonify({"ok": True, "backend": g_backend})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/focus")
def focus():
    try:
        if _ensure_main_window():
            g_dlg.set_focus()
            return jsonify({"ok": True})
        return jsonify({"ok": False, "error": "메인 창 없음"}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/print_tree")
def print_tree():
    """컨트롤 트리 덤프 → 파일 저장 (식별자 찾을 때 사용)"""
    try:
        if not _ensure_main_window():
            return jsonify({"ok": False, "error": "메인 창 없음"}), 404
        buf = io.StringIO()
        _stdout = sys.stdout
        try:
            sys.stdout = buf
            g_dlg.print_control_identifiers()
        finally:
            sys.stdout = _stdout
        text = buf.getvalue()
        out_path = os.path.join(os.getcwd(), "control_tree.txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(text)
        sample = "\n".join(text.splitlines()[:50])
        return jsonify({"ok": True, "file": out_path, "preview": sample})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/click")
def click():
    """특정 컨트롤 클릭 (invoke 지원 시 invoke 사용)"""
    try:
        spec = request.json or {}
        ctrl = _find_control(spec)
        # invoke() 지원이면 invoke, 아니면 click_input
        try:
            ctrl.invoke()
        except Exception:
            ctrl.click_input()
        return jsonify({"ok": True})
    except ElementNotFoundError:
        return jsonify({"ok": False, "error": "컨트롤을 찾지 못했습니다."}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/set_text")
def set_text():
    """입력란(Edit)에 텍스트 세팅"""
    try:
        data = request.json or {}
        text = data.get("text", "")
        ctrl = _find_control(data)
        # set_edit_text 또는 type_keys 시도
        try:
            ctrl.set_edit_text(text)
        except Exception:
            ctrl.type_keys("^a{BACKSPACE}")
            ctrl.type_keys(text, with_spaces=True)
        return jsonify({"ok": True})
    except ElementNotFoundError:
        return jsonify({"ok": False, "error": "컨트롤을 찾지 못했습니다."}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/get_text")
def get_text():
    """라벨/Text 컨트롤의 텍스트 가져오기"""
    try:
        spec = request.json or {}
        ctrl = _find_control(spec)
        return jsonify({"ok": True, "text": ctrl.window_text()})
    except ElementNotFoundError:
        return jsonify({"ok": False, "error": "컨트롤을 찾지 못했습니다."}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/wait")
def wait_for():
    """특정 컨트롤이 나타날 때까지 대기 (exists/visible/ready)"""
    try:
        spec = request.json or {}
        timeout = float(spec.pop("timeout", 30))
        state = spec.pop("state", "exists ready visible")
        ctrl = _find_control(spec)
        ctrl.wait(state, timeout=timeout)
        return jsonify({"ok": True})
    except ElementNotFoundError:
        return jsonify({"ok": False, "error": "컨트롤을 찾지 못했습니다."}), 404
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/screenshot")
def screenshot():
    """메인 창 스크린샷 파일 저장"""
    try:
        if not _ensure_main_window():
            return jsonify({"ok": False, "error": "메인 창 없음"}), 404
        img = g_dlg.capture_as_image()
        out_path = os.path.join(os.getcwd(), "window.png")
        img.save(out_path)
        return jsonify({"ok": True, "file": out_path})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.post("/close")
def close():
    """메인 창 닫기(가능하면 우아하게)"""
    try:
        if not _ensure_main_window():
            return jsonify({"ok": True, "note": "이미 닫혀있음"})
        g_dlg.close()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

if __name__ == "__main__":
    # 로컬 전용 바인딩
    app.run(host="127.0.0.1", port=5001, debug=False)
