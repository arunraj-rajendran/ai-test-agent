from pathlib import Path
from playwright.sync_api import sync_playwright


LOGIN_URL = "https://nextgen-qa.iom.int/auth"
AUTH_FILE = Path("auth/auth_state.json")


def main():

    AUTH_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with sync_playwright() as p:

        browser = p.chromium.launch(
            headless=False
        )

        context = browser.new_context()

        page = context.new_page()

        print("Opening login page...")
        page.goto(
            LOGIN_URL,
            wait_until="domcontentloaded"
        )

        print()
        print("=" * 60)
        print("MANUAL AUTHENTICATION REQUIRED")
        print("=" * 60)
        print()
        print("1. Enter username")
        print("2. Enter password")
        print("3. Complete MFA")
        print("4. Navigate to the authenticated application")
        print()
        print("When authentication is complete,")
        print("return to this terminal and press ENTER.")
        print("=" * 60)

        input("\nPress ENTER after successful authentication...")

        print("\nSaving authentication state...")

        context.storage_state(
            path=str(AUTH_FILE)
        )

        print(
            f"\nAuthentication state saved to:"
            f"\n{AUTH_FILE}"
        )

        browser.close()


if __name__ == "__main__":
    main()