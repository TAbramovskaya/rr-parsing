
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from config import (
    DOCS_DOCUMENT_IDS,
    GOOGLE_CREDENTIALS_FILE,
    GOOGLE_TOKEN_FILE,
)


SCOPES = [
    "https://www.googleapis.com/auth/documents",
]


def get_google_docs_service():
    """Authorize the user and create a Google Docs API service."""

    credentials = None

    try:
        credentials = Credentials.from_authorized_user_file(
            GOOGLE_TOKEN_FILE,
            SCOPES,
        )
    except FileNotFoundError:
        pass

    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())

    if not credentials or not credentials.valid:
        flow = InstalledAppFlow.from_client_secrets_file(
            GOOGLE_CREDENTIALS_FILE,
            SCOPES,
        )

        credentials = flow.run_local_server(port=0)

        with open(GOOGLE_TOKEN_FILE, "w", encoding="utf-8") as token_file:
            token_file.write(credentials.to_json())

    return build(
        "docs",
        "v1",
        credentials=credentials,
    )


def get_document_tabs(service, docs_document_id):
    """Retrieve all document tabs, including nested tabs."""

    document = service.documents().get(
        documentId=docs_document_id,
        includeTabsContent=True,
    ).execute()

    return document.get("tabs", [])


def find_tab_by_title(tabs, title):
    """Find a tab by title, including nested tabs."""

    for tab in tabs:
        properties = tab.get("tabProperties", {})

        if properties.get("title") == title:
            return tab

        child_tabs = tab.get("childTabs", [])

        result = find_tab_by_title(child_tabs, title)

        if result:
            return result

    return None


def create_chapter_tab(service, book_name, chapter_title, docs_document_id):
    """Create a chapter tab inside the corresponding book tab."""

    tabs = get_document_tabs(service, docs_document_id)

    book_tab = None

    for tab in tabs:
        properties = tab.get("tabProperties", {})

        if properties.get("title") == book_name:
            book_tab = tab
            break

    if book_tab is None:
        raise RuntimeError(
            f"Book tab not found: {book_name}"
        )

    book_tab_id = book_tab["tabProperties"]["tabId"]

    existing_chapter = find_tab_by_title(
        book_tab.get("childTabs", []),
        chapter_title
    )

    if existing_chapter:
        raise RuntimeError(
            f"Chapter tab already exists: {chapter_title}"
        )

    service.documents().batchUpdate(
        documentId=docs_document_id,
        body={
            "requests": [
                {
                    "addDocumentTab": {
                        "tabProperties": {
                            "title": chapter_title,
                            "parentTabId": book_tab_id,
                        }
                    }
                }
            ]
        },
    ).execute()

    updated_tabs = get_document_tabs(service, docs_document_id)

    updated_book_tab = find_tab_by_title(
        updated_tabs,
        book_name
    )

    if updated_book_tab is None:
        raise RuntimeError(
            f"Could not retrieve book tab: {book_name}"
        )

    chapter_tab = find_tab_by_title(
        updated_book_tab.get("childTabs", []),
        chapter_title
    )

    if chapter_tab is None:
        raise RuntimeError(
            f"Could not retrieve created chapter tab: {chapter_title}"
        )

    return chapter_tab["tabProperties"]["tabId"]


def write_chapter_text(service, tab_id, chapter_text, docs_document_id):
    """Insert chapter text into the specified tab."""

    if not chapter_text.strip():
        raise ValueError("Chapter text is empty.")

    service.documents().batchUpdate(
        documentId=docs_document_id,
        body={
            "requests": [
                {
                    "insertText": {
                        "endOfSegmentLocation": {
                            "tabId": tab_id,
                        },
                        "text": chapter_text + "\n",
                    }
                }
            ]
        },
    ).execute()


def save_chapter_to_google_docs(
    book_name,
    short_name,
    chapter_number,
    chapter_text,
    document_number
):
    """Create a chapter tab and save its text."""

    service = get_google_docs_service()

    chapter_title = f"{short_name} {chapter_number}"

    docs_document_id = DOCS_DOCUMENT_IDS[document_number]

    tab_id = create_chapter_tab(
        service,
        book_name,
        chapter_title,
        docs_document_id
    )

    write_chapter_text(
        service,
        tab_id,
        chapter_text,
        docs_document_id
    )

    print(f"Chapter saved to Google Docs: {chapter_title}")

    return True
