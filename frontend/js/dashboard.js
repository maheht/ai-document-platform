
const API_BASE_URL = "http://localhost:8000";

document.addEventListener("DOMContentLoaded", () => {
    loadDashboardStats();
    loadRecentDocuments();
});

function getAuthToken() {
    return localStorage.getItem("access_token");
}

function handleUnauthorized() {
    localStorage.removeItem("access_token");
    window.location.href = "index.html";
}

async function loadDashboardStats() {
    const token = getAuthToken();

    if (!token) {
        window.location.href = "index.html";
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/documents/stats`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                }
            }
        );

        if (response.status === 401) {
            handleUnauthorized();
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load dashboard statistics.");
        }

        const stats = await response.json();

        document.getElementById("totalDocuments").textContent =
            stats.total_documents;

        document.getElementById("processedDocuments").textContent =
            stats.processed_documents;

        document.getElementById("processingDocuments").textContent =
            stats.processing_documents;

        document.getElementById("aiSummaries").textContent =
            stats.ai_summaries;

    } catch (error) {
        console.error("Dashboard statistics error:", error);
    }
}

async function loadRecentDocuments() {
    const token = getAuthToken();
    const tableBody = document.getElementById("recentDocuments");

    if (!token) {
        window.location.href = "index.html";
        return;
    }

    try {
        const response = await fetch(
            `${API_BASE_URL}/documents/?page=1&limit=5&sort_by=date_desc`,
            {
                method: "GET",
                headers: {
                    "Authorization": `Bearer ${token}`,
                    "Content-Type": "application/json"
                }
            }
        );

        if (response.status === 401) {
            handleUnauthorized();
            return;
        }

        if (!response.ok) {
            throw new Error("Failed to load recent documents.");
        }

        const documents = await response.json();

        tableBody.innerHTML = "";

        if (!Array.isArray(documents) || documents.length === 0) {
            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 4;
            cell.className = "empty-state";
            cell.textContent = "No documents to display yet.";

            row.appendChild(cell);
            tableBody.appendChild(row);
            return;
        }

        documents.forEach((doc) => {
            const row = document.createElement("tr");

            const nameCell = document.createElement("td");
            nameCell.textContent = doc.title || doc.original_filename || "Untitled";

            const typeCell = document.createElement("td");
            typeCell.textContent = doc.document_type || "-";

            const dateCell = document.createElement("td");

            if (doc.document_date) {
                const date = new Date(doc.document_date);

                dateCell.textContent = Number.isNaN(date.getTime())
                    ? doc.document_date
                    : date.toLocaleDateString();
            } else {
                dateCell.textContent = "-";
            }

            const statusCell = document.createElement("td");
            statusCell.textContent = doc.processing_status || "pending";

            row.appendChild(nameCell);
            row.appendChild(typeCell);
            row.appendChild(dateCell);
            row.appendChild(statusCell);

            tableBody.appendChild(row);
        });

    } catch (error) {
        console.error("Recent documents error:", error);

        tableBody.innerHTML = "";

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 4;
        cell.className = "empty-state";
        cell.textContent = "Unable to load documents.";

        row.appendChild(cell);
        tableBody.appendChild(row);
    }
}
