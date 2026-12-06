
const API_BASE_URL = "http://localhost:8000";

const token = localStorage.getItem("access_token");

const params = new URLSearchParams(window.location.search);
const documentId = params.get("id");

const detailMessage = document.getElementById("detailMessage");
const downloadButton = document.getElementById("downloadButton");
const deleteButton = document.getElementById("deleteButton");

const editButton = document.getElementById("editButton");
const editFormContainer = document.getElementById("editFormContainer");
const editDocumentForm = document.getElementById("editDocumentForm");
const saveChangesButton = document.getElementById("saveChangesButton");
const cancelEditButton = document.getElementById("cancelEditButton");

let currentDocument = null;

function showMessage(message, type = "info") {
    detailMessage.textContent = message;
    detailMessage.className = `message ${type}`;
}

function setText(id, value) {
    document.getElementById(id).textContent = value || "-";
}

function formatDate(value) {
    if (!value) return "-";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) return value;

    return date.toLocaleDateString();
}

function displayDocument(doc) {
    const filename = doc.original_filename || doc.title;

    const extension = filename.includes(".")
        ? filename.split(".").pop().toUpperCase()
        : "FILE";

    setText("fileIcon", extension);
    setText("documentHeading", filename);
    setText("documentStatus", doc.status);
    setText("documentTitle", doc.title);
    setText("documentType", doc.document_type);
    setText("documentDate", formatDate(doc.document_date));
    setText("processingStatus", doc.processing_status);
    setText("originalFilename", doc.original_filename);
    setText("documentId", `#${doc.id}`);

    setText(
        "documentDescription",
        doc.description || "No description available."
    );

    setText(
        "aiSummary",
        doc.ai_summary || "No AI summary available."
    );
}

async function loadDocument() {
    if (!token) {
        window.location.href = "index.html";
        return;
    }

    if (!documentId || !/^\d+$/.test(documentId)) {
        showMessage("Invalid document ID.", "error");
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/documents/${documentId}`,
            {
                headers: {
                    Authorization: `Bearer ${token}`
                }
            }
        );

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "index.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Document could not be found.");
        }

        const doc = await response.json();
        currentDocument = doc;

        displayDocument(doc);

        showMessage("Document loaded successfully.", "success");

    } catch (error) {
        showMessage(error.message, "error");
    }
}


// EDIT DOCUMENT

function openEditForm() {
    if (!currentDocument) return;

    document.getElementById("editTitle").value =
        currentDocument.title || "";

    document.getElementById("editDocumentType").value =
        currentDocument.document_type || "other";

    document.getElementById("editDocumentDate").value =
        currentDocument.document_date
            ? currentDocument.document_date.substring(0, 10)
            : "";

    document.getElementById("editDescription").value =
        currentDocument.description || "";

    editFormContainer.hidden = false;
    editButton.hidden = true;

    showMessage("Edit your document information.");
}

function closeEditForm() {
    editFormContainer.hidden = true;
    editButton.hidden = false;
}

async function saveDocumentChanges(event) {
    event.preventDefault();

    if (!currentDocument) return;

    const updatedDocument = {
        title: document.getElementById("editTitle").value.trim(),
        document_type: document.getElementById("editDocumentType").value,
        document_date:
            document.getElementById("editDocumentDate").value || null,
        description:
            document.getElementById("editDescription").value.trim() || null
    };

    if (!updatedDocument.title) {
        showMessage("Document title is required.", "error");
        return;
    }

    try {
        saveChangesButton.disabled = true;

        showMessage("Saving document changes...");

        const response = await fetch(
            `${API_BASE_URL}/documents/${documentId}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json",
                    Authorization: `Bearer ${token}`
                },
                body: JSON.stringify(updatedDocument)
            }
        );

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "index.html";
            return;
        }

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || "Document update failed."
            );
        }

        currentDocument = result;

        displayDocument(currentDocument);

        closeEditForm();

        showMessage("Document updated successfully.", "success");

    } catch (error) {
        showMessage(error.message, "error");

    } finally {
        saveChangesButton.disabled = false;
    }
}


// DOWNLOAD DOCUMENT

async function downloadDocument() {
    if (!currentDocument) return;

    try {
        downloadButton.disabled = true;
        showMessage("Preparing download...");

        const response = await fetch(
            `${API_BASE_URL}/documents/${documentId}/download`,
            {
                headers: {
                    Authorization: `Bearer ${token}`
                }
            }
        );

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "index.html";
            return;
        }

        if (!response.ok) {
            throw new Error("Download failed. Please try again.");
        }

        const blob = await response.blob();
        const fileUrl = URL.createObjectURL(blob);

        const link = document.createElement("a");
        link.href = fileUrl;
        link.download =
            currentDocument.original_filename ||
            `document-${documentId}`;

        document.body.appendChild(link);
        link.click();
        link.remove();

        setTimeout(() => {
            URL.revokeObjectURL(fileUrl);
        }, 1000);

        showMessage("Download started successfully.", "success");

    } catch (error) {
        showMessage(error.message, "error");

    } finally {
        downloadButton.disabled = false;
    }
}


// DELETE DOCUMENT

async function deleteDocument() {
    if (!currentDocument) return;

    const confirmed = window.confirm(
        "Are you sure you want to permanently delete this document?"
    );

    if (!confirmed) return;

    try {
        deleteButton.disabled = true;

        const response = await fetch(
            `${API_BASE_URL}/documents/${documentId}`,
            {
                method: "DELETE",
                headers: {
                    Authorization: `Bearer ${token}`
                }
            }
        );

        if (response.status === 401) {
            localStorage.removeItem("access_token");
            window.location.href = "index.html";
            return;
        }

        const result = await response.json();

        if (!response.ok) {
            throw new Error(
                result.detail || "Document deletion failed."
            );
        }

        alert("Document deleted successfully.");

        window.location.href = "documents.html";

    } catch (error) {
        showMessage(error.message, "error");
        deleteButton.disabled = false;
    }
}


// EVENT LISTENERS

editButton.addEventListener("click", openEditForm);

cancelEditButton.addEventListener("click", closeEditForm);

editDocumentForm.addEventListener(
    "submit",
    saveDocumentChanges
);

downloadButton.addEventListener("click", downloadDocument);

deleteButton.addEventListener("click", deleteDocument);


// LOAD DOCUMENT

loadDocument();
