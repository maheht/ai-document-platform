
const API_BASE_URL = "http://localhost:8000";

const uploadForm = document.getElementById("uploadForm");
const fileInput = document.getElementById("fileInput");
const fileName = document.getElementById("fileName");
const uploadMessage = document.getElementById("uploadMessage");

const uploadButton = uploadForm.querySelector(
    'button[type="submit"]'
);

// Display the selected file name
fileInput.addEventListener("change", () => {
    if (fileInput.files.length > 0) {
        fileName.textContent = fileInput.files[0].name;
    } else {
        fileName.textContent = "No file selected";
    }
});

// Display success and error messages
function showMessage(message, type) {
    uploadMessage.textContent = message;
    uploadMessage.className = `upload-message ${type}`;
}

// Upload document
uploadForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    const token = localStorage.getItem("access_token");

    if (!token) {
        window.location.href = "index.html";
        return;
    }

    const selectedFile = fileInput.files[0];

    if (!selectedFile) {
        showMessage("Please select a file.", "error");
        return;
    }

    if (selectedFile.size > 10 * 1024 * 1024) {
        showMessage("File size must not exceed 10 MB.", "error");
        return;
    }

    const formData = new FormData();

    formData.append(
        "title",
        document.getElementById("title").value.trim()
    );

    formData.append(
        "document_type",
        document.getElementById("documentType").value
    );

    formData.append(
        "document_date",
        document.getElementById("documentDate").value
    );

    formData.append(
        "description",
        document.getElementById("description").value.trim()
    );

    formData.append("file", selectedFile);

    try {
        uploadButton.disabled = true;
        uploadButton.textContent = "Uploading...";

        showMessage("Uploading document...", "info");

        const response = await fetch(
            `${API_BASE_URL}/documents/upload`,
            {
                method: "POST",
                headers: {
                    "Authorization": `Bearer ${token}`
                },
                body: formData
            }
        );

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "index.html";
            return;
        }

        const result = await response.json();

        if (!response.ok) {
            const errorMessage =
                typeof result.detail === "string"
                    ? result.detail
                    : JSON.stringify(result.detail || result);

            throw new Error(errorMessage);
        }

        showMessage(
            "Document uploaded successfully! Redirecting to Documents...",
            "success"
        );

        uploadForm.reset();
        fileName.textContent = "No file selected";

        setTimeout(() => {
            window.location.href = "documents.html";
        }, 1500);

    } catch (error) {
        console.error("Upload error:", error);

        showMessage(
            error.message || "Failed to upload document.",
            "error"
        );

    } finally {
        uploadButton.disabled = false;
        uploadButton.textContent = "Upload Document";
    }
});
