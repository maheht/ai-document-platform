
const API_BASE_URL = "http://localhost:8000";

document.addEventListener("DOMContentLoaded", () => {
    const tableBody = document.getElementById("documentsTableBody");
    const messageBox = document.getElementById("documentsMessage");
    const searchInput = document.getElementById("documentSearch");
    const typeFilter = document.getElementById("documentType");
    const sortSelect = document.getElementById("documentSort");

    function getAuthToken() {
        return localStorage.getItem("access_token");
    }

    function handleUnauthorized() {
        localStorage.removeItem("access_token");
        window.location.href = "index.html";
    }

    function showMessage(message, type = "info") {
        messageBox.textContent = message;
        messageBox.className = `message ${type}`;
    }

    function createCell(text) {
        const cell = document.createElement("td");
        cell.textContent = text || "-";
        return cell;
    }

    function formatDate(value) {
        if (!value) return "-";

        const date = new Date(value);

        return Number.isNaN(date.getTime())
            ? value
            : date.toLocaleDateString();
    }

    async function loadDocuments() {
        const token = getAuthToken();

        if (!token) {
            handleUnauthorized();
            return;
        }

        tableBody.replaceChildren();

        const loadingRow = document.createElement("tr");
        const loadingCell = createCell("Loading documents...");
        loadingCell.colSpan = 5;
        loadingRow.appendChild(loadingCell);
        tableBody.appendChild(loadingRow);

        const params = new URLSearchParams({
            page: "1",
            limit: "100",
            sort_by: sortSelect.value
        });

        if (searchInput.value.trim()) {
            params.set("search", searchInput.value.trim());
        }

        if (typeFilter.value) {
            params.set("document_type", typeFilter.value);
        }

        try {
            const response = await fetch(
                `${API_BASE_URL}/documents/?${params.toString()}`,
                {
                    method: "GET",
                    headers: {
                        Authorization: `Bearer ${token}`
                    }
                }
            );

            if (response.status === 401) {
                handleUnauthorized();
                return;
            }

            if (!response.ok) {
                throw new Error("Failed to load documents.");
            }

            const documents = await response.json();

            if (!Array.isArray(documents)) {
                throw new Error("Unexpected response from server.");
            }

            tableBody.replaceChildren();

            if (documents.length === 0) {
                const row = document.createElement("tr");
                const cell = createCell("No documents found.");
                cell.colSpan = 5;
                row.appendChild(cell);
                tableBody.appendChild(row);
                return;
            }

            documents.forEach((doc) => {
                const row = document.createElement("tr");

                row.appendChild(createCell(doc.title));
                row.appendChild(createCell(doc.document_type));
                row.appendChild(createCell(formatDate(doc.document_date)));
                row.appendChild(
                    createCell(doc.processing_status || doc.status)
                );

                const actionsCell = document.createElement("td");

                const viewLink = document.createElement("a");
                viewLink.href =
                    `document-detail.html?id=${encodeURIComponent(doc.id)}`;
                viewLink.textContent = "View";
                viewLink.className = "action-link";

                const downloadButton = document.createElement("button");
                downloadButton.type = "button";
                downloadButton.textContent = "Download";
                downloadButton.className = "action-button";
                downloadButton.dataset.action = "download";
                downloadButton.dataset.id = doc.id;

                const deleteButton = document.createElement("button");
                deleteButton.type = "button";
                deleteButton.textContent = "Delete";
                deleteButton.className = "action-button";
                deleteButton.dataset.action = "delete";
                deleteButton.dataset.id = doc.id;

                actionsCell.append(
                    viewLink,
                    downloadButton,
                    deleteButton
                );

                row.appendChild(actionsCell);
                tableBody.appendChild(row);
            });

            showMessage("", "info");

        } catch (error) {
            console.error("Documents loading error:", error);

            tableBody.replaceChildren();

            const row = document.createElement("tr");
            const cell = createCell("Unable to load documents.");
            cell.colSpan = 5;
            row.appendChild(cell);
            tableBody.appendChild(row);

            showMessage(error.message, "error");
        }
    }

    async function downloadDocument(documentId) {
        const token = getAuthToken();

        try {
            const response = await fetch(
                `${API_BASE_URL}/documents/${documentId}/download`,
                {
                    headers: {
                        Authorization: `Bearer ${token}`
                    }
                }
            );

            if (response.status === 401) {
                handleUnauthorized();
                return;
            }

            if (!response.ok) {
                throw new Error("Download failed.");
            }

            const blob = await response.blob();
            const fileUrl = URL.createObjectURL(blob);

            const link = document.createElement("a");
            link.href = fileUrl;
            link.download = `document-${documentId}`;

            document.body.appendChild(link);
            link.click();
            link.remove();

            setTimeout(() => URL.revokeObjectURL(fileUrl), 1000);

            showMessage("Download started.", "success");

        } catch (error) {
            showMessage(error.message, "error");
        }
    }

    async function deleteDocument(documentId) {
        if (!window.confirm("Are you sure you want to delete this document?")) {
            return;
        }

        const token = getAuthToken();

        try {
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
                handleUnauthorized();
                return;
            }

            const result = await response.json();

            if (!response.ok) {
                throw new Error(
                    result.detail || "Could not delete document."
                );
            }

            showMessage("Document deleted successfully.", "success");
            await loadDocuments();

        } catch (error) {
            showMessage(error.message, "error");
        }
    }

    tableBody.addEventListener("click", (event) => {
        const button = event.target.closest("button[data-action]");

        if (!button) return;

        if (button.dataset.action === "download") {
            downloadDocument(button.dataset.id);
        }

        if (button.dataset.action === "delete") {
            deleteDocument(button.dataset.id);
        }
    });

    searchInput.addEventListener("input", loadDocuments);
    typeFilter.addEventListener("change", loadDocuments);
    sortSelect.addEventListener("change", loadDocuments);

    loadDocuments();
});
