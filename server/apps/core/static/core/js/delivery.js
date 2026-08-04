(() => {
 "use strict";

 const POLL_INTERVAL_MS = 1000;
 const MAX_POLL_ATTEMPTS = 120;

 function initializeDeliveryFrontend() {
 const campaignsButton = document.getElementById(
 "nav-campaigns"
 );

 const importsButton = document.getElementById(
 "nav-recipient-imports"
 );

 const deliveriesButton = document.getElementById(
 "nav-deliveries"
 );

 const campaignsSection = document.getElementById(
 "campaigns-section"
 );

 const importsSection = document.getElementById(
 "recipient-imports-section"
 );

 const deliveriesSection = document.getElementById(
 "deliveries-section"
 );

 const campaignSelect = document.getElementById(
 "delivery-campaign-select"
 );

 const messageElement = document.getElementById(
 "delivery-message"
 );

 const summary = document.getElementById(
 "delivery-summary"
 );

 const sendButton = document.getElementById(
 "send-campaign-button"
 );

 const cancelButton = document.getElementById(
 "cancel-campaign-button"
 );

 const refreshButton = document.getElementById(
 "refresh-delivery-button"
 );

 const recipientBody = document.getElementById(
 "delivery-recipient-body"
 );

 if (
 !deliveriesButton
 || !deliveriesSection
 || !campaignSelect
 ) {
 console.error(
 "Delivery frontend elements are missing."
 );

 return;
 }

 function getCsrfToken() {
 const token = document.querySelector(
 "[name=csrfmiddlewaretoken]"
 );

 return token ? token.value : "";
 }

 function showMessage(message, type = "info") {
 messageElement.textContent = message;
 messageElement.className =
 `frontend-message frontend-message-${type}`;
 }

 function clearMessage() {
 messageElement.textContent = "";
 messageElement.className = "";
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

 function formatDate(value) {
 if (!value) {
 return "—";
 }

 const date = new Date(value);

 if (Number.isNaN(date.getTime())) {
 return value;
 }

 return date.toLocaleString();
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

 const response = await fetch(
 url,
 requestOptions
 );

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

 let message =
 apiError?.message
 || `Request failed with status ${response.status}.`;

 if (apiError?.details) {
 message += ` ${JSON.stringify(
 apiError.details
 )}`;
 }

 throw new Error(message);
 }

 return payload;
 }

 function showDeliveries() {
 if (campaignsSection) {
 campaignsSection.hidden = true;
 }

 if (importsSection) {
 importsSection.hidden = true;
 }

 deliveriesSection.hidden = false;

 campaignsButton?.classList.remove("active");
 importsButton?.classList.remove("active");
 deliveriesButton.classList.add("active");

 window.history.replaceState(
 null,
 "",
 "#deliveries"
 );
 }

 function hideDeliveries() {
 deliveriesSection.hidden = true;
 deliveriesButton.classList.remove("active");
 }

 function setRecipientMessage(message) {
 recipientBody.innerHTML = "";

 const row = document.createElement("tr");
 const cell = document.createElement("td");

 cell.colSpan = 6;
 cell.textContent = message;

 row.appendChild(cell);
 recipientBody.appendChild(row);
 }

 async function loadCampaigns() {
 const selectedId = campaignSelect.value;

 campaignSelect.disabled = true;
 campaignSelect.innerHTML = "";

 const loadingOption =
 document.createElement("option");

 loadingOption.value = "";
 loadingOption.textContent =
 "Loading campaigns...";

 campaignSelect.appendChild(loadingOption);

 try {
 const payload = await apiRequest(
 "/api/v1/campaigns/?page_size=50"
 );

 const campaigns = extractItems(payload);

 campaignSelect.innerHTML = "";

 const defaultOption =
 document.createElement("option");

 defaultOption.value = "";
 defaultOption.textContent =
 "Select a campaign";

 campaignSelect.appendChild(defaultOption);

 campaigns.forEach((campaign) => {
 const option =
 document.createElement("option");

 option.value = campaign.id;
 option.textContent =
 `${campaign.name} (${campaign.status})`;

 if (campaign.id === selectedId) {
 option.selected = true;
 }

 campaignSelect.appendChild(option);
 });

 if (campaigns.length === 0) {
 showMessage(
 "No campaigns are available.",
 "warning"
 );
 }
 } catch (error) {
 campaignSelect.innerHTML = "";

 const errorOption =
 document.createElement("option");

 errorOption.value = "";
 errorOption.textContent =
 "Unable to load campaigns";

 campaignSelect.appendChild(errorOption);

 showMessage(error.message, "error");
 } finally {
 campaignSelect.disabled = false;
 }
 }

 function renderStatistics(statistics) {
 summary.hidden = false;

 document.getElementById(
 "delivery-campaign-name"
 ).textContent = statistics.campaign_name;

 document.getElementById(
 "delivery-campaign-status"
 ).textContent = statistics.campaign_status;

 document.getElementById(
 "delivery-total"
 ).textContent = statistics.total;

 document.getElementById(
 "delivery-pending"
 ).textContent = statistics.pending;

 document.getElementById(
 "delivery-sent"
 ).textContent = statistics.sent;

 document.getElementById(
 "delivery-failed"
 ).textContent = statistics.failed;

 document.getElementById(
 "delivery-completion"
 ).textContent =
 `${statistics.completion_percentage}%`;

 document.getElementById(
 "delivery-progress-bar"
 ).style.width =
 `${statistics.completion_percentage}%`;

 sendButton.hidden =
 statistics.campaign_status !== "draft";

 sendButton.disabled =
 statistics.pending === 0;

 cancelButton.hidden =
 statistics.campaign_status !== "sending";

 const failureReason = document.getElementById(
 "delivery-failure-reason"
 );

 if (statistics.failure_reason) {
 failureReason.textContent =
 statistics.failure_reason;

 failureReason.hidden = false;
 } else {
 failureReason.textContent = "";
 failureReason.hidden = true;
 }
 }

 async function loadStatistics() {
 const campaignId = campaignSelect.value;

 if (!campaignId) {
 summary.hidden = true;
 return null;
 }

 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/statistics/`
 );

 const statistics = unwrapData(payload);

 renderStatistics(statistics);

 return statistics;
 }

 async function loadRecipients() {
 const campaignId = campaignSelect.value;

 if (!campaignId) {
 setRecipientMessage(
 "Select a campaign to view recipients."
 );

 return;
 }

 setRecipientMessage(
 "Loading recipient delivery status..."
 );

 try {
 const payload = await apiRequest(
 `/api/v1/campaigns/${campaignId}/recipients/?page_size=100`
 );

 const recipients = extractItems(payload);

 recipientBody.innerHTML = "";

 if (recipients.length === 0) {
 setRecipientMessage(
 "This campaign has no accepted recipients."
 );

 return;
 }

 recipients.forEach((recipient) => {
 const row =
 document.createElement("tr");

 const values = [
 recipient.email,
 recipient.status,
 recipient.attempt_count,
 formatDate(
 recipient.last_attempt_at
 ),
 formatDate(recipient.sent_at),
 recipient.error_message || "—",
 ];

 values.forEach((value) => {
 const cell =
 document.createElement("td");

 cell.textContent = value ?? "—";
 row.appendChild(cell);
 });

 recipientBody.appendChild(row);
 });
 } catch (error) {
 setRecipientMessage(error.message);
 showMessage(error.message, "error");
 }
 }

 async function refreshDelivery() {
 clearMessage();

 if (!campaignSelect.value) {
 return null;
 }

 try {
 const statistics =
 await loadStatistics();

 await loadRecipients();

 return statistics;
 } catch (error) {
 showMessage(error.message, "error");
 return null;
 }
 }

 async function pollCampaign() {
 for (
 let attempt = 1;
 attempt <= MAX_POLL_ATTEMPTS;
 attempt += 1
 ) {
 const statistics =
 await refreshDelivery();

 if (!statistics) {
 return;
 }

 if (
 statistics.campaign_status
 !== "sending"
 ) {
 if (
 statistics.campaign_status
 === "completed"
 ) {
 showMessage(
 "Campaign delivery completed.",
 "success"
 );
 } else if (
 statistics.campaign_status
 === "failed"
 ) {
 showMessage(
 statistics.failure_reason
 || "Campaign delivery failed.",
 "error"
 );
 } else if (
 statistics.campaign_status
 === "cancelled"
 ) {
 showMessage(
 "Campaign delivery was cancelled.",
 "warning"
 );
 }

 await loadCampaigns();
 campaignSelect.value =
 statistics.campaign_id;

 return;
 }

 await new Promise((resolve) => {
 window.setTimeout(
 resolve,
 POLL_INTERVAL_MS
 );
 });
 }

 showMessage(
 "Delivery is still running. Use Refresh to check again.",
 "warning"
 );
 }

 async function sendCampaign() {
 const campaignId = campaignSelect.value;

 if (!campaignId) {
 showMessage(
 "Select a campaign.",
 "error"
 );

 return;
 }

 const confirmed = window.confirm(
 "Send this campaign to all pending recipients?"
 );

 if (!confirmed) {
 return;
 }

 sendButton.disabled = true;
 sendButton.textContent = "Starting...";

 try {
 await apiRequest(
 `/api/v1/campaigns/${campaignId}/send/`,
 {
 method: "POST",
 }
 );

 showMessage(
 "Campaign accepted for delivery.",
 "success"
 );

 await refreshDelivery();
 await pollCampaign();
 } catch (error) {
 showMessage(error.message, "error");
 } finally {
 sendButton.disabled = false;
 sendButton.textContent =
 "Send campaign";
 }
 }

 async function cancelCampaign() {
 const campaignId = campaignSelect.value;

 if (!campaignId) {
 return;
 }

 const confirmed = window.confirm(
 "Cancel this campaign delivery?"
 );

 if (!confirmed) {
 return;
 }

 cancelButton.disabled = true;

 try {
 await apiRequest(
 `/api/v1/campaigns/${campaignId}/cancel/`,
 {
 method: "POST",
 }
 );

 showMessage(
 "Campaign delivery cancelled.",
 "warning"
 );

 await refreshDelivery();
 await loadCampaigns();

 campaignSelect.value = campaignId;
 } catch (error) {
 showMessage(error.message, "error");
 } finally {
 cancelButton.disabled = false;
 }
 }

 deliveriesButton.addEventListener(
 "click",
 async () => {
 showDeliveries();
 clearMessage();

 await loadCampaigns();

 if (campaignSelect.value) {
 await refreshDelivery();
 }
 }
 );

 campaignsButton?.addEventListener(
 "click",
 hideDeliveries
 );

 importsButton?.addEventListener(
 "click",
 hideDeliveries
 );

 campaignSelect.addEventListener(
 "change",
 refreshDelivery
 );

 refreshButton?.addEventListener(
 "click",
 refreshDelivery
 );

 sendButton?.addEventListener(
 "click",
 sendCampaign
 );

 cancelButton?.addEventListener(
 "click",
 cancelCampaign
 );

 if (
 window.location.hash === "#deliveries"
 ) {
 showDeliveries();

 loadCampaigns().then(() => {
 if (campaignSelect.value) {
 refreshDelivery();
 }
 });
 }

 console.log(
 "Delivery frontend initialized."
 );
 }

 if (document.readyState === "loading") {
 document.addEventListener(
 "DOMContentLoaded",
 initializeDeliveryFrontend
 );
 } else {
 initializeDeliveryFrontend();
 }
})();