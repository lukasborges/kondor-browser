from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtNetwork import QNetworkRequest
from PySide6.QtWebEngineCore import qWebEngineChromiumVersion

UPDATE_SERVICE = "https://clients2.google.com/service/update2/crx"
CONTEXT = "ChromeWebStore"


def service_url(service: str, response: str, apps: list[str]) -> QUrl:
    query = f"response={response}&prodversion={qWebEngineChromiumVersion()}"
    query += "&acceptformat=crx2,crx3"
    query += "".join(f"&x={app}" for app in apps)
    return QUrl(f"{service}?{query}")


def redirected_request(url: QUrl) -> QNetworkRequest:
    request = QNetworkRequest(url)
    request.setAttribute(
        QNetworkRequest.Attribute.RedirectPolicyAttribute,
        QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy,
    )
    return request


def translated(text: str) -> str:
    return str(QCoreApplication.translate(CONTEXT, text))
