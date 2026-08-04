(() => {
 "use strict";

 const POLLING_INTERVAL_MS = 1000;
 const MAX_POLLING_ATTEMPTS = 120;

 const TERMINAL_IMPORT_STATUSES = new Set([
 "completed",
 "failed",
 ]);

 function initializeRecipientImports() {
 const campaignsButton = document.getElementById(
 "nav-campaigns"
 );

 const recipientImportsButton = document.getElementById(
 "nav-recipient-imports"
 );

 const campaignsSection = document.getElementById(
 "campaigns-section"
 );

 const recipientImportsSection = document.getElementById(
 "recipient-imports-section"
 );

 if (
 !campaignsButton
 || !recipientImportsButton
 || !campaignsSection
 || !recipientImportsSection
 ) {
 console.error(
 "Recipient-import navigation elements are missing."
 );

 return;
 }

 const uploadForm = document.getElementById(
 "recipient-import-form"
 );

 const campaignSelect = document.getElementById(
 "recipient-import-campaign"
 );

 const fileInput = document.getElementById(
 "recipient-import-file"
 );

 const submitButton = document.getElementById(
 "recipient-import-submit"
 );

 const messageElement = document.getElementById(
 "recipient-import-message"
 );

 const refreshHistoryButton = document.getElementById(
 "refresh-import-history"
 );

 const progressPanel = document.getElementById(
 "recipient-import-progress"
 );

 const importStatusElement = document.getElementById(
 "current-import-status"
 );

 const importTotalElement = document.getElementById(
 "current-import-total"
 );

 const importAcceptedElement = document.getElementById(
 "current-import-accepted"
 );

 const importRejectedElement = document.getElementById(
 "current-import-rejected"
 );

 const importErrorElement = document.getElementById(
 "current-import-error"
 );

 const importHistoryBody = document.getElementById(
 "recipient-import-history-body"
 );

 const rejectedRowsPanel = document.getElementById(
 "rejected-rows-panel"
 );

 const rejectedRowsBody = document.getElementById(
 "rejected-rows-body"
 );

 function getCsrfToken() {
 const tokenInput = document.querySelector(
 "[name=csrfmiddlewaretoken]"
 );

 return tokenInput ? tokenInput.value : "";
 }

 function getErrorDetails(details) {
 if (!details) {
 return "";
 }

 if (typeof details === "string") {
 return details;
 }

 if (Array.isArray(details)) {
 return details.join(" ");
 }

 if (typeof details === "object") {
 return Object.entries(details)
 .map(([field, value]) => {
 const formattedValue = Array.isArray(value)
 ? value.join(" ")
 : String(value);

 return `${field}: ${formattedValue}`;
 })
 .join(" ");
 }

 return String(details);
 }

 async function apiRequest(url, options = {}) {
 const requestOptions = {
 ...options,
 headers: {
 Accept: "application/json",
 ...(options.headers || {}),
 },
 };

 const method = (
 requestOptions.method || "GET"
 ).toUpperCase();

 if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
 const csrfToken = getCsrfToken();

 if (csrfToken) {
 requestOptions.headers["X-CSRFToken"] =
 csrfToken;
 }
 }

 const response = await fetch(url, requestOptions);

 let payload = null;

 try {
 payload = await response.json();
 } catch (error) {
 payload = null;
 }

 if (
 !response.ok
 || payload?.success === false
 ) {
 const apiError = payload?.error;

 let errorMessage =
 apiError?.message
 || `Request failed with status ${response.status}.`;

 const details = getErrorDetails(
 apiError?.details
 );

 if (details) {
 errorMessage += ` ${details}`;
 }

 throw new Error(errorMessage);
 }

 return payload;
 }

 function unwrapData(payload) {
 if (
 payload
 && Object.prototype.hasOwnProperty.call(
 payload,
 "data"
 )
 ) {
 return payload.data;
 }

 return payload;
 }

 function extractItems(payload) {
 const candidates = [
 payload?.data?.results,
 payload?.data?.items,
 payload?.data,
 payload?.results,
 payload?.items,
 payload,
 ];

 for (const candidate of candidates) {
 if (Array.isArray(candidate)) {
 return candidate;
 }
 }

 return [];
 }

 function showMessage(message, type = "info") {
 if (!messageElement) {
 return;
 }

 messageElement.textContent = message;
 messageElement.className =
 `frontend-message frontend-message-${type}`;
 }

 function clearMessage() {
 if (!messageElement) {
 return;
 }

 messageElement.textContent = "";
 messageElement.className = "";
 }

 function setActiveView(viewName) {
 const showCampaigns =
 viewName === "campaigns";

 campaignsSection.hidden = !showCampaigns;
 recipientImportsSection.hidden = showCampaigns;

 campaignsButton.classList.toggle(
 "active",
 showCampaigns
 );

 recipientImportsButton.classList.toggle(
 "active",
 !showCampaigns
 );

 campaignsButton.setAttribute(
 "aria-selected",
 String(showCampaigns)
 );

 recipientImportsButton.setAttribute(
 "aria-selected",
 String(!showCampaigns)
 );

 const hash = showCampaigns
 ? "#campaigns"
 : "#recipient-imports";

 window.history.replaceState(
 null,
 "",
 hash
 );
 }

 function formatDate(dateValue) {
 if (!dateValue) {
 return "—";
 }

 const parsedDate = new Date(dateValue);

 if (Number.isNaN(parsedDate.getTime())) {
 return dateValue;
 }

 return parsedDate.toLocaleString();
 }

 function setHistoryMessage(message) {
 if (!importHistoryBody) {
 return;
 }

 importHistoryBody.innerHTML = "";

 const row = document.createElement("tr");
 const cell = document.createElement("td");

 cell.colSpan = 7;
 cell.textContent = message;

 row.appendChild(cell);
 importHistoryBody.appendChild(row);
 }

 function setRejectedRowsMessage(message) {
 if (!rejectedRowsBody) {
 return;
 }

 rejectedRowsBody.innerHTML = "";

 const row = document.createElement("tr");
 const cell = document.createElement("td");

 cell.colSpan = 3;
 cell.textContent = message;

 row.appendChild(cell);
 rejectedRowsBody.appendChild(row);
 }

 async function loadDraftCampaigns() {
 if (!campaignSelect) {
 console.error(
 "Draft campaign select was not found."
 );

 return [];
 }

 const previouslySelectedCampaign =
 campaignSelect.value;

 campaignSelect.disabled = true;
 campaignSelect.innerHTML = "";

 const loadingOption =
 document.createElement("option");

 loadingOption.value = "";
 loadingOption.textContent =
 "Loading draft campaigns...";

 campaignSelect.appendChild(loadingOption);

 try {
 const payload = await apiRequest(
 "/api/v1/campaigns/?status=draft&page_size=50"
 );

 const campaigns = extractItems(payload)
 .filter((campaign) => {
 return (
 !campaign.status
 || campaign.status === "draft"
 );
 });

 campaignSelect.innerHTML = "";

 const defaultOption =
 document.createElement("option");

 defaultOption.value = "";
 defaultOption.textContent =
 "Select a draft campaign";

 campaignSelect.appendChild(defaultOption);

 campaigns.forEach((campaign) => {
 const option =
 document.createElement("option");

 option.value = campaign.id;
 option.textContent = campaign.name;

 if (
 campaign.id
 === previouslySelectedCampaign
 ) {
 option.selected = true;
 }

 campaignSelect.appendChild(option);
 });

 if (campaigns.length === 0) {
 campaignSelect.innerHTML = "";

 const noCampaignOption =
 document.createElement("option");

 noCampaignOption.value = "";
 noCampaignOption.textContent =
 "No draft campaigns available";

 campaignSelect.appendChild(
 noCampaignOption
 );

 showMessage(
 "No draft campaigns are available. "
 + "Create a draft campaign first.",
 "warning"
 );
 } else {
 clearMessage();
 }

 console.log(
 `Loaded ${campaigns.length} draft campaign(s).`
 );

 return campaigns;
 } catch (error) {
 campaignSelect.innerHTML = "";

 const errorOption =
 document.createElement("option");

 errorOption.value = "";
 errorOption.textContent =
 "Unable to load draft campaigns";

 campaignSelect.appendChild(errorOption);

 showMessage(
 error.message,
 "error"
 );

 console.error(
 "Unable to load draft campaigns:",
 error
 );

 return [];
 } finally {
 campaignSelect.disabled = false;
 }
 }

 function updateImportProgress(recipientImport) {
 if (!progressPanel || !recipientImport) {
 return;
 }

 progressPanel.hidden = false;

 if (importStatusElement) {
 importStatusElement.textContent =
 recipientImport.status || "—";
 }

 if (importTotalElement) {
 importTotalElement.textContent =
 recipientImport.total_rows ?? 0;
 }

 if (importAcceptedElement) {
 importAcceptedElement.textContent =
 recipientImport.accepted_rows ?? 0;
 }

 if (importRejectedElement) {
 importRejectedElement.textContent =
 recipientImport.rejected_rows ?? 0;
 }

 if (importErrorElement) {
 if (recipientImport.processing_error) {
 importErrorElement.textContent =
 recipientImport.processing_error;

 importErrorElement.hidden = false;
 } else {
 importErrorElement.textContent = "";
 importErrorElement.hidden = true;
 }
 }
 }

 async function loadRejectedRows(
 campaignId,
 importId
 ) {
 if (
 !rejectedRowsPanel
 || !rejectedRowsBody
 ) {
 return;
 }

 rejectedRowsPanel.hidden = false;

 setRejectedRowsMessage(
 "Loading rejected rows..."
 );

 try {
 const query = new URLSearchParams({
 import_id: importId,
 });

 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/rejected-rows/?${query.toString()}`
 );

 const rows = extractItems(payload);

 rejectedRowsBody.innerHTML = "";

 if (rows.length === 0) {
 setRejectedRowsMessage(
 "No rejected rows for this import."
 );

 return;
 }

 rows.forEach((rejectedRow) => {
 const tableRow =
 document.createElement("tr");

 const rowNumberCell =
 document.createElement("td");

 const emailCell =
 document.createElement("td");

 const reasonCell =
 document.createElement("td");

 rowNumberCell.textContent =
 rejectedRow.row_number ?? "—";

 emailCell.textContent =
 rejectedRow.original_data?.email
 || "—";

 reasonCell.textContent =
 rejectedRow.rejection_reason
 || "—";

 tableRow.append(
 rowNumberCell,
 emailCell,
 reasonCell
 );

 rejectedRowsBody.appendChild(
 tableRow
 );
 });
 } catch (error) {
 setRejectedRowsMessage(error.message);

 showMessage(
 error.message,
 "error"
 );
 }
 }

 async function loadImportHistory() {
 if (!campaignSelect) {
 return;
 }

 const campaignId = campaignSelect.value;

 if (!campaignId) {
 setHistoryMessage(
 "Select a campaign to view imports."
 );

 return;
 }

 setHistoryMessage(
 "Loading recipient imports..."
 );

 try {
 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/recipient-imports/`
 );

 const imports = extractItems(payload);

 importHistoryBody.innerHTML = "";

 if (imports.length === 0) {
 setHistoryMessage(
 "No recipient imports found."
 );

 return;
 }

 imports.forEach((recipientImport) => {
 const row =
 document.createElement("tr");

 const values = [
 recipientImport.original_filename,
 recipientImport.status,
 recipientImport.total_rows,
 recipientImport.accepted_rows,
 recipientImport.rejected_rows,
 formatDate(
 recipientImport.created_at
 ),
 ];

 values.forEach((value) => {
 const cell =
 document.createElement("td");

 cell.textContent =
 value ?? "—";

 row.appendChild(cell);
 });

 const actionsCell =
 document.createElement("td");

 const viewButton =
 document.createElement("button");

 viewButton.type = "button";
 viewButton.className =
 "button button-secondary";
 viewButton.textContent = "View";

 viewButton.addEventListener(
 "click",
 async () => {
 updateImportProgress(
 recipientImport
 );

 await loadRejectedRows(
 campaignId,
 recipientImport.id
 );
 }
 );

 actionsCell.appendChild(viewButton);
 row.appendChild(actionsCell);

 importHistoryBody.appendChild(row);
 });
 } catch (error) {
 setHistoryMessage(error.message);

 showMessage(
 error.message,
 "error"
 );
 }
 }

 async function pollImport(
 campaignId,
 importId
 ) {
 for (
 let attempt = 1;
 attempt <= MAX_POLLING_ATTEMPTS;
 attempt += 1
 ) {
 try {
 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/recipient-imports/${importId}/`
 );

 const recipientImport =
 unwrapData(payload);

 updateImportProgress(
 recipientImport
 );

 if (
 TERMINAL_IMPORT_STATUSES.has(
 recipientImport.status
 )
 ) {
 await loadImportHistory();

 if (
 recipientImport.status
 === "completed"
 ) {
 showMessage(
 "Recipient import completed.",
 "success"
 );

 await loadRejectedRows(
 campaignId,
 importId
 );
 } else {
 showMessage(
 recipientImport.processing_error
 || "Recipient import failed.",
 "error"
 );
 }

 return;
 }
 } catch (error) {
 showMessage(
 error.message,
 "error"
 );

 return;
 }

 await new Promise((resolve) => {
 window.setTimeout(
 resolve,
 POLLING_INTERVAL_MS
 );
 });
 }

 showMessage(
 "The import is still processing. "
 + "Use Refresh to check again.",
 "warning"
 );
 }

 async function uploadRecipientCSV(event) {
 event.preventDefault();
 clearMessage();

 const campaignId =
 campaignSelect?.value;

const uploadedFile = fileInput && fileInput.files ? fileInput.files[0] : null;

 if (!campaignId) {
 showMessage(
 "Select a draft campaign.",
 "error"
 );

 campaignSelect?.focus();

 return;
 }

 if (!uploadedFile) {
 showMessage(
 "Select a CSV file.",
 "error"
 );

 fileInput?.focus();

 return;
 }

 if (
 !uploadedFile.name
 .toLowerCase()
 .endsWith(".csv")
 ) {
 showMessage(
 "The selected file must use the .csv extension.",
 "error"
 );

 return;
 }

 const formData = new FormData();

 formData.append(
 "file",
 uploadedFile
 );

 if (submitButton) {
 submitButton.disabled = true;
 submitButton.textContent =
 "Uploading...";
 }

 try {
 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/recipient-imports/`,
 {
 method: "POST",
 body: formData,
 }
 );

 const recipientImport =
 unwrapData(payload);

 updateImportProgress(
 recipientImport
 );

 showMessage(
 "CSV accepted. Waiting for processing.",
 "success"
 );

 uploadForm.reset();
 campaignSelect.value = campaignId;

 await loadImportHistory();

 await pollImport(
 campaignId,
 recipientImport.id
 );
 } catch (error) {
 showMessage(
 error.message,
 "error"
 );

 console.error(
 "CSV upload failed:",
 error
 );
 } finally {
 if (submitButton) {
 submitButton.disabled = false;
 submitButton.textContent =
 "Upload and process CSV";
 }
 }
 }

 campaignsButton.addEventListener(
 "click",
 (event) => {
 event.preventDefault();
 setActiveView("campaigns");
 }
 );

 recipientImportsButton.addEventListener(
 "click",
 async (event) => {
 event.preventDefault();

 setActiveView("recipient-imports");

 const campaigns =
 await loadDraftCampaigns();

 if (
 campaignSelect?.value
 && campaigns.length > 0
 ) {
 await loadImportHistory();
 }
 }
 );

 campaignSelect?.addEventListener(
 "change",
 async () => {
 if (progressPanel) {
 progressPanel.hidden = true;
 }

 if (rejectedRowsPanel) {
 rejectedRowsPanel.hidden = true;
 }

 clearMessage();

 await loadImportHistory();
 }
 );

 refreshHistoryButton?.addEventListener(
 "click",
 async () => {
 await loadImportHistory();
 }
 );

 uploadForm?.addEventListener(
 "submit",
 uploadRecipientCSV
 );

 async function initializeView() {
 if (
 window.location.hash
 === "#recipient-imports"
 ) {
 setActiveView("recipient-imports");

 await loadDraftCampaigns();

 if (campaignSelect?.value) {
 await loadImportHistory();
 }
 } else {
 setActiveView("campaigns");
 }
 }

 initializeView();

 console.log(
 "Recipient-import frontend initialized."
 );
 }

 if (document.readyState === "loading") {
 document.addEventListener(
 "DOMContentLoaded",
 initializeRecipientImports
 );
 } else {
 initializeRecipientImports();
 }
})();