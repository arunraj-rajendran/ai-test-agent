from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright


HTML = """
<html>
<body>

<section>
    <h3>Supporting Documents</h3>

    <label>
        Upload file

        <input
            type="file"
            id="supportingUpload"
            multiple
            hidden
        />
    </label>

    <div id="attachments"></div>
</section>

<script>

const input = document.getElementById("supportingUpload");

input.addEventListener("change", () => {

    const container =
        document.getElementById("attachments");

    container.innerHTML = "";

    Array.from(input.files).forEach(file => {

        const row = document.createElement("div");

        row.className = "attachment-row";

        const name = document.createElement("span");
        name.textContent = file.name;

        const button = document.createElement("button");
        button.textContent = "Remove";

        button.onclick = () => {
            row.remove();
        };

        row.appendChild(name);
        row.appendChild(button);

        container.appendChild(row);
    });
});

</script>

</body>
</html>
"""


def test_attachment_actions():

    with TemporaryDirectory() as temp_dir:

        file_path = Path(temp_dir) / "Painting.pdf"

        file_path.write_bytes(
            b"sample passport content"
        )

        with sync_playwright() as playwright:

            browser = playwright.chromium.launch(
                headless=True
            )

            page = browser.new_page()

            page.set_content(HTML)

            # ----------------------------------
            # Upload file
            # ----------------------------------

            page.locator(
                "#supportingUpload"
            ).set_input_files(
                str(file_path)
            )

            # ----------------------------------
            # Verify attachment
            # ----------------------------------

            filename = page.get_by_text(
                "Painting.pdf",
                exact=True
            )

            assert filename.count() == 1

            # ----------------------------------
            # Remove attachment
            # ----------------------------------

            attachment = filename.locator(
                "xpath=ancestor::*["
                "contains(@class, 'attachment-row')"
                "][1]"
            )

            attachment.get_by_role(
                "button",
                name="Remove"
            ).click()

            # ----------------------------------
            # Verify removal
            # ----------------------------------

            assert page.get_by_text(
                "Painting.pdf",
                exact=True
            ).count() == 0

            print(
                "Attachment verification and removal tests passed."
            )

            browser.close()


if __name__ == "__main__":
    test_attachment_actions()