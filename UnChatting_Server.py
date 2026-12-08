import http.server
from http.server import ThreadingHTTPServer
import json
import os
import subprocess
import sys
import threading
import webbrowser
import requests
from browser import browser_action

PORT = 8000
running_processes = {}

class LiveWorkspaceHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
                                                                                      
        route_path = self.path.split("?", 1)[0].split("#", 1)[0]
        is_app_route = (
            route_path in ("/", "/index.html", "/Chat.html", "/UnChatting_Chat.html")
            or __import__("re").fullmatch(
                r"/(?:c|p)/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}/?",
                route_path
            ) is not None
        )
        if is_app_route:
            candidates = ("UnChatting_Chat.html", "index.html", "Chat.html", "UnChatting_Updated.html")
            target = next((name for name in candidates if os.path.isfile(name)), None)
            if target:
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                with open(target, "rb") as f:
                    self.wfile.write(f.read())
                return
            self.send_error(404, "HTML application file not found")
            return
        return super().do_GET()


    def do_POST(self):
        content_length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(content_length)

        try:
            data = json.loads(post_data.decode("utf-8"))
        except Exception:
            self.send_error_json("Некорректный JSON запрос", 400)
            return

                                         
        if self.path == "/api/kill-command":
            task_id = str(data.get("task_id", ""))
            proc = running_processes.get(task_id)

            if proc and proc.poll() is None:
                proc.terminate()
                self.send_success_json({
                    "status": "success",
                    "message": "Команда остановлена"
                })
            else:
                self.send_error_json("Активная команда не найдена", 404)

            return

        if self.path == "/api/proxy-check":

            proxy_type = str(data.get("type", "socks5")).lower()
            proxy_host = str(data.get("host", "")).strip()

            try:
                proxy_port = int(data.get("port", 0))
            except (TypeError, ValueError):
                self.send_error_json("Некорректный порт прокси", 400)
                return

            if proxy_type not in ("socks5", "http"):
                self.send_error_json("Неподдерживаемый тип прокси", 400)
                return

            if not proxy_host:
                self.send_error_json("Не указан адрес прокси", 400)
                return

            if not 1 <= proxy_port <= 65535:
                self.send_error_json("Некорректный порт прокси", 400)
                return

            scheme = "socks5h" if proxy_type == "socks5" else "http"

            proxy_url = f"{scheme}://{proxy_host}:{proxy_port}"

            proxies = {
                "http": proxy_url,
                "https": proxy_url
            }

            try:
                response = requests.get(
                    "https://api.ipify.org?format=json",
                    proxies=proxies,
                    timeout=30
                )

                response.raise_for_status()

                external_ip = response.json().get("ip")

                if not external_ip:
                    raise ValueError("Внешний IP не получен")

                self.send_success_json({
                    "status": "success",
                    "external_ip": external_ip,
                    "proxy_type": proxy_type
                })

            except Exception as e:
                import traceback
                traceback.print_exc()

                self.send_error_json(
                    f"Ошибка подключения через прокси: {str(e)}",
                    502
                )

            return

        browser_routes = {
            "/api/browser/search": "search",
            "/api/browser/open": "open",
            "/api/browser/read": "read",
            "/api/browser/click": "click"
        }

        if self.path in browser_routes:
            action = browser_routes[self.path]

            try:
                result = browser_action(action, data)

                self.send_success_json({
                    "status": "success",
                    **result
                })

            except ValueError as e:
                self.send_error_json(str(e), 400)

            except Exception as e:
                self.send_error_json(
                    f"Ошибка Browser: {str(e)}",
                    502
                )

            return


        folder = data.get("folder", "").strip()
        if not folder:
            self.send_error_json("Не указан путь к папке проекта", 400)
            return

        target_folder = os.path.abspath(os.path.expanduser(folder))

                                       
        if self.path == "/api/list-files":
            if not os.path.exists(target_folder) or not os.path.isdir(target_folder):
                self.send_error_json(f"Папка не найдена: {folder}", 404)
                return

            ignore_dirs = {'.git', 'node_modules', '__pycache__', '.venv', 'venv', '.idea', '.vscode', 'dist', 'build'}
            file_list = []

            try:
                for root, dirs, files in os.walk(target_folder):
                    dirs[:] = [d for d in dirs if d not in ignore_dirs]
                    rel_root = os.path.relpath(root, target_folder)
                    for file in files:
                        rel_path = file if rel_root == "." else os.path.join(rel_root, file)
                        file_list.append(rel_path.replace("\\", "/"))

                self.send_success_json({
                    "status": "success",
                    "folder": target_folder,
                    "total_files": len(file_list),
                    "files": file_list[:250]
                })
            except Exception as e:
                self.send_error_json(f"Ошибка сканирования: {str(e)}", 500)

                         
        elif self.path == "/api/read-file":
            filename = data.get("filename", "").strip()
            target_file = os.path.abspath(os.path.join(target_folder, filename))

            try:
                if os.path.normcase(os.path.commonpath([target_folder, target_file])) != os.path.normcase(target_folder):
                    self.send_error_json("Выход за пределы директории запрещен", 403)
                    return
            except ValueError:
                self.send_error_json("Недопустимый путь к файлу", 403)
                return

            if not os.path.exists(target_file) or os.path.isdir(target_file):
                self.send_error_json(f"Файл '{filename}' не найден", 404)
                return

            try:
                with open(target_file, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                self.send_success_json({"status": "success", "filename": filename, "content": content})
            except Exception as e:
                self.send_error_json(f"Ошибка чтения: {str(e)}", 500)

                                     
        elif self.path == "/api/save-file":
            filename = data.get("filename", "").strip()
            content = data.get("content", "")
            target_file = os.path.abspath(os.path.join(target_folder, filename))

            try:
                if os.path.normcase(os.path.commonpath([target_folder, target_file])) != os.path.normcase(target_folder):
                    self.send_error_json("Выход за пределы директории запрещен", 403)
                    return
            except ValueError:
                self.send_error_json("Недопустимый путь к файлу", 403)
                return

            try:
                os.makedirs(os.path.dirname(target_file), exist_ok=True)
                with open(target_file, "w", encoding="utf-8") as f:
                    f.write(content)
                self.send_success_json({"status": "success", "path": target_file})
            except Exception as e:
                self.send_error_json(f"Ошибка записи: {str(e)}", 500)


                                                    
        elif self.path == "/api/run-command-stream":
            command = data.get("command", "").strip()
            task_id = str(data.get("task_id", ""))

            if not command:
                self.send_error_json("Команда не указана", 400)
                return

            if not task_id:
                self.send_error_json("Не указан task_id", 400)
                return

            if not os.path.isdir(target_folder):
                self.send_error_json("Папка проекта не найдена", 404)
                return

            try:
                proc = subprocess.Popen(
                    command,
                    shell=True,
                    cwd=target_folder,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    bufsize=1
                )

                running_processes[task_id] = proc

                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()

                try:
                    for line in proc.stdout:
                        message = {
                            "type": "chunk",
                            "output": line
                        }

                        self.wfile.write(
                            f"data: {json.dumps(message, ensure_ascii=False)}\n\n".encode("utf-8")
                        )
                        self.wfile.flush()

                    returncode = proc.wait()

                    done_message = {
                        "type": "done",
                        "returncode": returncode,
                        "output": ""
                    }

                    self.wfile.write(
                        f"data: {json.dumps(done_message, ensure_ascii=False)}\n\n".encode("utf-8")
                    )
                    self.wfile.flush()

                finally:
                    running_processes.pop(task_id, None)

            except Exception as e:
                running_processes.pop(task_id, None)

                try:
                    message = {
                        "type": "error",
                        "message": str(e)
                    }
                    self.wfile.write(
                        f"data: {json.dumps(message, ensure_ascii=False)}\n\n".encode("utf-8")
                    )
                    self.wfile.flush()
                except Exception:
                    pass

        else:
            self.send_error_json("Эндпоинт не существует", 404)

    def send_success_json(self, payload):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def send_error_json(self, message, code=400):
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"status": "error", "message": message}, ensure_ascii=False).encode("utf-8"))

if __name__ == "__main__":
    httpd = ThreadingHTTPServer(("127.0.0.1", PORT), LiveWorkspaceHandler)
    print("—" * 57)
    print(f"Сервер запущен: http://localhost:{PORT} (Открыть CTRL+ЛКМ)")
    print("Остановить сервер: CTRL+C (При выборе нажать Y и Enter)")
    print("—" * 57)
    print("[+] UnChatting успешно запущен!")
    print("Приятного пользования UnChatting!")
    print("")
    print("===========Логи Сервера==========")

    webbrowser.open(f"http://localhost:{PORT}")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)