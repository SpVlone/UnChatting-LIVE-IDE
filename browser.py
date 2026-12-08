import ipaddress
import socket
import threading
from urllib.parse import urlparse, quote_plus
from playwright.sync_api import sync_playwright

MAX_PAGE_TEXT = 20000
MAX_LINKS = 100
MAX_HISTORY = 100
PAGE_TIMEOUT = 15000

browser_state = {
    "url": None,
    "links": [],
    "history": []
}

browser_lock = threading.RLock()

def validate_public_url(url, resolve_dns=True):
    if not isinstance(url, str) or not url.strip():
        raise ValueError("Адрес сайта не указан.")

    url = url.strip()

    try:
        parsed = urlparse(url)
        hostname = parsed.hostname
        port = parsed.port
    except ValueError:
        raise ValueError("Некорректный URL.")

    if parsed.scheme.lower() not in ("http", "https"):
        raise ValueError("Разрешены только HTTP и HTTPS.")

    if not hostname:
        raise ValueError("Некорректный адрес сайта.")

    if parsed.username or parsed.password:
        raise ValueError("Адреса с логином и паролем запрещены.")

    if port is not None and not 1 <= port <= 65535:
        raise ValueError("Некорректный порт сайта.")

    host = hostname.lower().rstrip(".")

    blocked_suffixes = (
        ".localhost",
        ".local",
        ".internal",
        ".lan",
        ".test",
        ".invalid",
        ".home.arpa"
    )

    if (
        host == "localhost"
        or any(host.endswith(suffix) for suffix in blocked_suffixes)
    ):
        raise ValueError("Доступ к локальным адресам запрещён.")

    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        ip = None

    if ip is not None:
        if not ip.is_global:
            raise ValueError(
                "Доступ к локальным и служебным IP запрещён."
            )
        return url

    if not resolve_dns:
        return url

    try:
        addresses = socket.getaddrinfo(
            host,
            port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM
        )
    except socket.gaierror:
        raise ValueError("Не удалось определить IP сайта.")

    if not addresses:
        raise ValueError("У сайта не найден IP-адрес.")

    for address in addresses:
        try:
            ip = ipaddress.ip_address(address[4][0])
        except ValueError:
            raise ValueError("Получен некорректный IP-адрес.")

        if not ip.is_global:
            raise ValueError(
                "Доступ к локальным и служебным IP запрещён."
            )

    return url

def get_proxy_config(data):
    proxy_data = data.get("proxy") or {}

    if not isinstance(proxy_data, dict):
        raise ValueError("Некорректные настройки прокси.")

    if not proxy_data.get("enabled"):
        return None

    proxy_type = str(
        proxy_data.get("type", "socks5")
    ).lower().strip()

    host = str(
        proxy_data.get("host", "")
    ).strip()

    try:
        port = int(proxy_data.get("port", 0))
    except (TypeError, ValueError):
        raise ValueError("Некорректный порт прокси.")

    if proxy_type not in ("socks5", "http"):
        raise ValueError("Неподдерживаемый тип прокси.")

    if (
        not host
        or any(char in host for char in "/\\@?#")
        or not 1 <= port <= 65535
    ):
        raise ValueError("Некорректные настройки прокси.")

    return {
        "server": f"{proxy_type}://{host}:{port}"
    }

def extract_links(page):
    links = page.locator("a[href]").evaluate_all("""
        elements => elements.map(a => ({
            text: (
                a.innerText ||
                a.getAttribute('aria-label') ||
                ''
            ).trim(),
            url: a.href
        }))
    """)

    result = []

    for link in links:
        url = link.get("url", "")
        text = link.get("text", "")

        if not url.startswith(("http://", "https://")):
            continue

        if not text:
            continue

        result.append({
            "text": text[:200],
            "url": url
        })

        if len(result) >= MAX_LINKS:
            break

    return result

def save_browser_state(url, links):
    browser_state["url"] = url
    browser_state["links"] = links

    browser_state["history"].append({
        "url": url
    })

    browser_state["history"] = browser_state["history"][
        -MAX_HISTORY:
    ]


def get_page_result(page, resolve_dns=True):
    url = validate_public_url(
        page.url,
        resolve_dns=resolve_dns
    )

    title = page.title()
    text = page.locator("body").inner_text()
    links = extract_links(page)

    save_browser_state(url, links)

    return {
        "status": "success",
        "url": url,
        "title": title,
        "text": text[:MAX_PAGE_TEXT],
        "links": [
            {
                "index": index + 1,
                **link
            }
            for index, link in enumerate(links)
        ]
    }

def browser_action(action, data):
    if not isinstance(data, dict):
        raise ValueError("Некорректные данные браузера.")

    proxy = get_proxy_config(data)
    resolve_dns = not bool(proxy)

    with browser_lock:
        with sync_playwright() as playwright:

            launch_options = {
                "headless": True
            }

            if proxy:
                launch_options["proxy"] = proxy

            browser = playwright.chromium.launch(
                **launch_options
            )

            print("[LunoX Browser] Proxy:", proxy)
            print("[LunoX Browser] Launch options:", launch_options)

            try:
                page = browser.new_page()
                page.set_default_timeout(PAGE_TIMEOUT)

                def protect_request(route):
                    try:
                        validate_public_url(
                            route.request.url,
                            resolve_dns=resolve_dns
                        )

                        route.continue_()

                    except Exception:
                        route.abort()

                page.route("**/*", protect_request)

                if action == "search":
                    query = str(
                        data.get("query", "")
                    ).strip()

                    if not query:
                        raise ValueError(
                            "Не указан поисковый запрос."
                        )

                    search_url = (
                        "https://www.google.com/search?q="
                        + quote_plus(query)
                    )

                    validate_public_url(
                        search_url,
                        resolve_dns=resolve_dns
                    )

                    page.goto(
                        search_url,
                        wait_until="domcontentloaded"
                    )

                    results = page.locator(
                        "a:has(h3)"
                    ).evaluate_all("""
                        elements => elements.map(a => ({
                            title: a.innerText.trim(),
                            url: a.href
                        }))
                    """)

                    filtered_results = []

                    for item in results:
                        title = item.get("title", "")
                        url = item.get("url", "")

                        if not title:
                            continue

                        if not url.startswith(
                            ("http://", "https://")
                        ):
                            continue

                        try:
                            validate_public_url(
                                url,
                                resolve_dns=resolve_dns
                            )
                        except ValueError:
                            continue

                        filtered_results.append({
                            "title": title[:300],
                            "url": url
                        })

                        if len(filtered_results) >= 10:
                            break

                    return {
                        "status": "success",
                        "query": query,
                        "results": filtered_results
                    }

                if action == "open":
                    url = validate_public_url(
                        str(data.get("url", "")).strip(),
                        resolve_dns=resolve_dns
                    )

                elif action in ("read", "click"):
                    url = browser_state.get("url")

                    if not url:
                        raise ValueError(
                            "Сначала откройте страницу."
                        )

                    validate_public_url(
                        url,
                        resolve_dns=resolve_dns
                    )

                else:
                    raise ValueError(
                        "Неизвестная операция браузера."
                    )

                page.goto(
                    url,
                    wait_until="domcontentloaded"
                )

                if action == "click":
                    try:
                        index = int(
                            data.get("link_index", 0)
                        )
                    except (TypeError, ValueError):
                        raise ValueError(
                            "Некорректный номер ссылки."
                        )

                    links = extract_links(page)

                    if index < 1 or index > len(links):
                        raise ValueError(
                            "Ссылка с таким номером не найдена."
                        )

                    target_url = validate_public_url(
                        links[index - 1]["url"],
                        resolve_dns=resolve_dns
                    )

                    page.goto(
                        target_url,
                        wait_until="domcontentloaded"
                    )

                return get_page_result(page, resolve_dns=resolve_dns)

            finally:
                browser.close()

def get_browser_history():
    with browser_lock:
        return list(browser_state["history"])


def get_current_browser_state():
    with browser_lock:
        return {
            "url": browser_state["url"],
            "links": list(browser_state["links"]),
            "history": list(browser_state["history"])
        }
