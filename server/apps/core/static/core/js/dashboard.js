"use strict";

/*
 * Bulk Notification Dispatcher
 * Campaign dashboard
 *
 * All campaign operations call the Django REST API.
 */

const CAMPAIGN_API_URL = "/api/v1/campaigns/";
const HEALTH_API_URL = "/health/";

const state = {
 page: 1,
 pageSize: 10,
 status: "",
 totalPages: 1,
 totalCampaigns: 0,
 visibleCampaignCount: 0,
 deleteCampaignId: null,
 campaignListController: null,
 toastTimeoutId: null,
};


/*
 * DOM elements
 */

const elements = {
 // Service status
 serviceStatusIndicator: document.getElementById(
 "service-status-indicator"
 ),
 serviceStatusText: document.getElementById(
 "service-status-text"
 ),

 // Statistic cards
 allCount: document.getElementById("all-count"),
 draftCount: document.getElementById("draft-count"),
 sendingCount: document.getElementById("sending-count"),
 completedCount: document.getElementById("completed-count"),
 failedCount: document.getElementById("failed-count"),
 cancelledCount: document.getElementById("cancelled-count"),

 // Filters
 statusFilter: document.getElementById("status-filter"),
 pageSizeFilter: document.getElementById("page-size-filter"),
 refreshButton: document.getElementById("refresh-button"),

 // Campaign list states
 campaignLoading: document.getElementById("campaign-loading"),
 campaignError: document.getElementById("campaign-error"),
 campaignEmpty: document.getElementById("campaign-empty"),
 campaignTableWrapper: document.getElementById(
 "campaign-table-wrapper"
 ),
 campaignTableBody: document.getElementById(
 "campaign-table-body"
 ),

 // Pagination
 paginationContainer: document.getElementById(
 "pagination-container"
 ),
 paginationSummary: document.getElementById(
 "pagination-summary"
 ),
 paginationPage: document.getElementById("pagination-page"),
 previousPageButton: document.getElementById(
 "previous-page-button"
 ),
 nextPageButton: document.getElementById(
 "next-page-button"
 ),

 // Create campaign buttons
 createCampaignButton: document.getElementById(
 "create-campaign-button"
 ),
 emptyCreateButton: document.getElementById(
 "empty-create-button"
 ),

 // Campaign form dialog
 campaignFormDialog: document.getElementById(
 "campaign-form-dialog"
 ),
 campaignForm: document.getElementById("campaign-form"),
 campaignFormTitle: document.getElementById(
 "campaign-form-title"
 ),
 campaignFormEyebrow: document.getElementById(
 "campaign-form-eyebrow"
 ),
 campaignFormError: document.getElementById(
 "campaign-form-error"
 ),
 campaignId: document.getElementById("campaign-id"),
 campaignName: document.getElementById("campaign-name"),
 campaignSubject: document.getElementById(
 "campaign-subject"
 ),
 campaignBodyTemplate: document.getElementById(
 "campaign-body-template"
 ),
 campaignSubmitButton: document.getElementById(
 "campaign-submit-button"
 ),

 // Campaign detail dialog
 campaignDetailDialog: document.getElementById(
 "campaign-detail-dialog"
 ),
 campaignDetailError: document.getElementById(
 "campaign-detail-error"
 ),
 campaignDetailContent: document.getElementById(
 "campaign-detail-content"
 ),
 detailName: document.getElementById("detail-name"),
 detailId: document.getElementById("detail-id"),
 detailStatus: document.getElementById("detail-status"),
 detailSubject: document.getElementById("detail-subject"),
 detailBodyTemplate: document.getElementById(
 "detail-body-template"
 ),
 detailCreatedAt: document.getElementById(
 "detail-created-at"
 ),
 detailUpdatedAt: document.getElementById(
 "detail-updated-at"
 ),
 detailStartedAt: document.getElementById(
 "detail-started-at"
 ),
 detailCompletedAt: document.getElementById(
 "detail-completed-at"
 ),
 detailFailedAt: document.getElementById(
 "detail-failed-at"
 ),
 detailCancelledAt: document.getElementById(
 "detail-cancelled-at"
 ),
 detailFailureReason: document.getElementById(
 "detail-failure-reason"
 ),

 // Delete confirmation dialog
 deleteDialog: document.getElementById("delete-dialog"),
 deleteCampaignName: document.getElementById(
 "delete-campaign-name"
 ),
 deleteError: document.getElementById("delete-error"),
 confirmDeleteButton: document.getElementById(
 "confirm-delete-button"
 ),

 // Toast
 toast: document.getElementById("toast"),
};


/*
 * Initialization
 */

document.addEventListener(
 "DOMContentLoaded",
 initializeDashboard
);


function initializeDashboard() {
 if (!validateRequiredElements()) {
 return;
 }

 state.status = elements.statusFilter.value;
 state.pageSize = Number(elements.pageSizeFilter.value) || 10;

 registerEventListeners();

 checkServiceHealth();

 // Load the campaign table and summary cards independently.
 loadCampaigns();
 loadStatusCounts();
}


function validateRequiredElements() {
 const missingElements = Object.entries(elements)
 .filter(function ([, element]) {
 return element === null;
 })
 .map(function ([name]) {
 return name;
 });

 if (missingElements.length === 0) {
 return true;
 }

 console.error(
 "Dashboard initialization failed. Missing elements:",
 missingElements
 );

 return false;
}


/*
 * Event listeners
 */

function registerEventListeners() {
 elements.createCampaignButton.addEventListener(
 "click",
 openCreateDialog
 );

 elements.emptyCreateButton.addEventListener(
 "click",
 openCreateDialog
 );

 elements.refreshButton.addEventListener(
 "click",
 refreshDashboard
 );

 elements.statusFilter.addEventListener(
 "change",
 handleStatusFilterChange
 );

 elements.pageSizeFilter.addEventListener(
 "change",
 handlePageSizeChange
 );

 elements.previousPageButton.addEventListener(
 "click",
 goToPreviousPage
 );

 elements.nextPageButton.addEventListener(
 "click",
 goToNextPage
 );

 elements.campaignForm.addEventListener(
 "submit",
 submitCampaignForm
 );

 elements.campaignTableBody.addEventListener(
 "click",
 handleTableAction
 );

 elements.confirmDeleteButton.addEventListener(
 "click",
 deleteCampaign
 );

 document
 .querySelectorAll("[data-close-dialog]")
 .forEach(function (button) {
 button.addEventListener("click", function () {
 closeDialog(button.dataset.closeDialog);
 });
 });

 registerDialogBackdropClose(elements.campaignFormDialog);
 registerDialogBackdropClose(elements.campaignDetailDialog);
 registerDialogBackdropClose(elements.deleteDialog);

 elements.campaignFormDialog.addEventListener(
 "close",
 resetCampaignFormDialog
 );

 elements.deleteDialog.addEventListener(
 "close",
 resetDeleteDialog
 );
}


function refreshDashboard() {
 loadCampaigns();
 loadStatusCounts();
 checkServiceHealth();
}


function handleStatusFilterChange() {
 state.status = elements.statusFilter.value;
 state.page = 1;

 loadCampaigns();
}


function handlePageSizeChange() {
 const selectedPageSize = Number(
 elements.pageSizeFilter.value
 );

 state.pageSize = Number.isFinite(selectedPageSize)
 ? selectedPageSize
 : 10;

 state.page = 1;

 loadCampaigns();
}


function goToPreviousPage() {
 if (state.page <= 1) {
 return;
 }

 state.page -= 1;
 loadCampaigns();
}


function goToNextPage() {
 if (state.page >= state.totalPages) {
 return;
 }

 state.page += 1;
 loadCampaigns();
}


function registerDialogBackdropClose(dialog) {
 dialog.addEventListener("click", function (event) {
 if (event.target !== dialog) {
 return;
 }

 const rectangle = dialog.getBoundingClientRect();

 const clickedInsideDialog =
 event.clientX >= rectangle.left &&
 event.clientX <= rectangle.right &&
 event.clientY >= rectangle.top &&
 event.clientY <= rectangle.bottom;

 if (!clickedInsideDialog) {
 dialog.close();
 }
 });
}


function closeDialog(dialogId) {
 const dialog = document.getElementById(dialogId);

 if (dialog && dialog.open) {
 dialog.close();
 }
}


/*
 * Health check
 */

async function checkServiceHealth() {
 setServiceStatus("checking");

 try {
 const payload = await apiRequest(HEALTH_API_URL);

 if (payload.data?.status !== "healthy") {
 throw new Error("The service reported an unhealthy status.");
 }

 setServiceStatus("healthy");
 } catch (error) {
 console.error("Health check failed:", error);
 setServiceStatus("unhealthy");
 }
}


function setServiceStatus(status) {
 const statusConfiguration = {
 checking: {
 className: "status-indicator status-checking",
 text: "Checking service",
 },
 healthy: {
 className: "status-indicator status-healthy",
 text: "Service healthy",
 },
 unhealthy: {
 className: "status-indicator status-unhealthy",
 text: "Service unavailable",
 },
 };

 const configuration =
 statusConfiguration[status] ||
 statusConfiguration.unhealthy;

 elements.serviceStatusIndicator.className =
 configuration.className;

 elements.serviceStatusText.textContent =
 configuration.text;
}


/*
 * REST API helper
 */

async function apiRequest(url, options = {}) {
 const method = String(options.method || "GET").toUpperCase();

 const requestOptions = {
 method,
 credentials: "same-origin",
 headers: {
 Accept: "application/json",
 ...(options.headers || {}),
 },
 };

 if (options.signal) {
 requestOptions.signal = options.signal;
 }

 const stateChangingMethods = [
 "POST",
 "PATCH",
 "PUT",
 "DELETE",
 ];

 if (stateChangingMethods.includes(method)) {
 const csrfToken = getCookie("csrftoken");

 if (csrfToken) {
 requestOptions.headers["X-CSRFToken"] = csrfToken;
 }
 }

 if (options.body !== undefined) {
 requestOptions.headers["Content-Type"] =
 "application/json";

 requestOptions.body = JSON.stringify(options.body);
 }

 let response;

 try {
 response = await fetch(url, requestOptions);
 } catch (error) {
 if (error.name === "AbortError") {
 throw error;
 }

 const networkError = new Error(
 "Unable to connect to the server. Check that Docker and the web service are running."
 );

 networkError.code = "NETWORK_ERROR";
 networkError.status = 0;

 throw networkError;
 }

 let payload = null;

 const contentType =
 response.headers.get("content-type") || "";

 if (contentType.includes("application/json")) {
 try {
 payload = await response.json();
 } catch (error) {
 const responseError = new Error(
 `The server returned invalid JSON with HTTP status ${response.status}.`
 );

 responseError.code = "INVALID_SERVER_RESPONSE";
 responseError.status = response.status;

 throw responseError;
 }
 }

 if (!payload) {
 const responseError = new Error(
 `The server returned a non-JSON response with HTTP status ${response.status}.`
 );

 responseError.code = "INVALID_SERVER_RESPONSE";
 responseError.status = response.status;

 throw responseError;
 }

 if (!response.ok || payload.success !== true) {
 const apiError = new Error(
 payload.error?.message ||
 `The request failed with HTTP status ${response.status}.`
 );

 apiError.code =
 payload.error?.code || "API_REQUEST_FAILED";

 apiError.details =
 payload.error?.details || null;

 apiError.status = response.status;

 throw apiError;
 }

 return payload;
}


/*
 * Campaign list
 */

async function loadCampaigns() {
 if (state.campaignListController) {
 state.campaignListController.abort();
 }

 state.campaignListController = new AbortController();

 setCampaignLoadingState();

 const queryParameters = new URLSearchParams({
 page: String(state.page),
 page_size: String(state.pageSize),
 });

 if (state.status) {
 queryParameters.set("status", state.status);
 }

 try {
 const payload = await apiRequest(
 `${CAMPAIGN_API_URL}?${queryParameters.toString()}`,
 {
 signal: state.campaignListController.signal,
 }
 );

 const campaigns = Array.isArray(payload.data)
 ? payload.data
 : [];

 const metadata = payload.meta || {
 count: campaigns.length,
 page: state.page,
 page_size: state.pageSize,
 total_pages: 1,
 next: null,
 previous: null,
 };

 state.visibleCampaignCount = campaigns.length;
 state.totalCampaigns = Number(metadata.count) || 0;

 renderCampaigns(campaigns);
 renderPagination(metadata);
 } catch (error) {
 if (error.name === "AbortError") {
 return;
 }

 /*
 * If deleting the final item on the final page made the current
 * page invalid, return to the previous page automatically.
 */
 if (
 error.status === 404 &&
 state.page > 1
 ) {
 state.page -= 1;
 loadCampaigns();
 return;
 }

 renderCampaignError(error);
 } finally {
 state.campaignListController = null;
 }
}


function setCampaignLoadingState() {
 elements.campaignLoading.classList.remove("hidden");

 elements.campaignError.classList.add("hidden");
 elements.campaignEmpty.classList.add("hidden");
 elements.campaignTableWrapper.classList.add("hidden");
 elements.paginationContainer.classList.add("hidden");

 elements.refreshButton.disabled = true;
}


function renderCampaigns(campaigns) {
 elements.refreshButton.disabled = false;
 elements.campaignLoading.classList.add("hidden");
 elements.campaignError.classList.add("hidden");

 elements.campaignTableBody.replaceChildren();

 if (campaigns.length === 0) {
 elements.campaignEmpty.classList.remove("hidden");
 elements.campaignTableWrapper.classList.add("hidden");
 elements.paginationContainer.classList.add("hidden");

 return;
 }

 elements.campaignEmpty.classList.add("hidden");
 elements.campaignTableWrapper.classList.remove("hidden");
 elements.paginationContainer.classList.remove("hidden");

 campaigns.forEach(function (campaign) {
 elements.campaignTableBody.insertAdjacentHTML(
 "beforeend",
 renderCampaignRow(campaign)
 );
 });
}


function renderCampaignRow(campaign) {
 const campaignId = escapeHtml(campaign.id);
 const campaignName = escapeHtml(campaign.name);
 const campaignSubject = escapeHtml(campaign.subject);
 const campaignStatus = escapeHtml(campaign.status);
 const isDraft = campaign.status === "draft";

 const editTitle = isDraft
 ? "Edit campaign"
 : "Only draft campaigns can be edited";

 const deleteTitle = isDraft
 ? "Delete campaign"
 : "Only draft campaigns can be deleted";

 return `
 <tr>
 <td>
 <span class="campaign-name">
 ${campaignName}
 </span>

 <span class="campaign-id">
 ${campaignId}
 </span>
 </td>

 <td>
 <span
 class="campaign-subject"
 title="${campaignSubject}"
 >
 ${campaignSubject}
 </span>
 </td>

 <td>
 <span
 class="status-badge status-${campaignStatus}"
 >
 ${campaignStatus}
 </span>
 </td>

 <td>
 ${escapeHtml(formatDate(campaign.created_at))}
 </td>

 <td class="actions-column">
 <div class="row-actions">
 <button
 class="text-button"
 type="button"
 data-action="view"
 data-id="${campaignId}"
 >
 View
 </button>

 <button
 class="text-button"
 type="button"
 data-action="edit"
 data-id="${campaignId}"
 title="${escapeHtml(editTitle)}"
 ${isDraft ? "" : "disabled"}
 >
 Edit
 </button>

 <button
 class="text-button text-button-danger"
 type="button"
 data-action="delete"
 data-id="${campaignId}"
 data-name="${campaignName}"
 title="${escapeHtml(deleteTitle)}"
 ${isDraft ? "" : "disabled"}
 >
 Delete
 </button>
 </div>
 </td>
 </tr>
 `;
}


function renderPagination(metadata) {
 const count = Number(metadata.count) || 0;
 const currentPage = Number(metadata.page) || 1;
 const totalPages = Math.max(
 Number(metadata.total_pages) || 1,
 1
 );

 state.page = currentPage;
 state.totalPages = totalPages;

 const campaignWord =
 count === 1 ? "campaign" : "campaigns";

 elements.paginationSummary.textContent =
 `${count} ${campaignWord} total`;

 elements.paginationPage.textContent =
 `Page ${currentPage} of ${totalPages}`;

 elements.previousPageButton.disabled =
 !metadata.previous || currentPage <= 1;

 elements.nextPageButton.disabled =
 !metadata.next || currentPage >= totalPages;
}


function renderCampaignError(error) {
 elements.refreshButton.disabled = false;
 elements.campaignLoading.classList.add("hidden");
 elements.campaignEmpty.classList.add("hidden");
 elements.campaignTableWrapper.classList.add("hidden");
 elements.paginationContainer.classList.add("hidden");

 showMessage(
 elements.campaignError,
 formatError(error)
 );
}


/*
 * Campaign summary counts
 */

async function loadStatusCounts() {
 setStatisticCardsLoading();

 const statusElements = {
 draft: elements.draftCount,
 sending: elements.sendingCount,
 completed: elements.completedCount,
 failed: elements.failedCount,
 cancelled: elements.cancelledCount,
 };

 try {
 const allCampaignsRequest = apiRequest(
 `${CAMPAIGN_API_URL}?page_size=1`
 );

 const statusRequests = Object.keys(statusElements).map(
 function (status) {
 const parameters = new URLSearchParams({
 status,
 page_size: "1",
 });

 return apiRequest(
 `${CAMPAIGN_API_URL}?${parameters.toString()}`
 );
 }
 );

 const responses = await Promise.all([
 allCampaignsRequest,
 ...statusRequests,
 ]);

const allCampaignsResponse = responses[0];
 const statusResponses = responses.slice(1);

 elements.allCount.textContent = String(
 allCampaignsResponse.meta?.count ?? 0
 );

 Object.keys(statusElements).forEach(
 function (status, index) {
 statusElements[status].textContent = String(
 statusResponses[index].meta?.count ?? 0
 );
 }
 );
 } catch (error) {
 console.error(
 "Unable to load campaign summary counts:",
 error
 );

 elements.allCount.textContent = "—";

 Object.values(statusElements).forEach(
 function (element) {
 element.textContent = "—";
 }
 );
 }
}


function setStatisticCardsLoading() {
 elements.allCount.textContent = "—";
 elements.draftCount.textContent = "—";
 elements.sendingCount.textContent = "—";
 elements.completedCount.textContent = "—";
 elements.failedCount.textContent = "—";
 elements.cancelledCount.textContent = "—";
}


/*
 * Campaign table actions
 */

function handleTableAction(event) {
 const actionButton = event.target.closest(
 "[data-action]"
 );

 if (!actionButton || actionButton.disabled) {
 return;
 }

 const action = actionButton.dataset.action;
 const campaignId = actionButton.dataset.id;

 if (!campaignId) {
 return;
 }

 switch (action) {
 case "view":
 openCampaignDetail(campaignId);
 break;

 case "edit":
 openEditDialog(campaignId);
 break;

 case "delete":
 openDeleteDialog(
 campaignId,
 actionButton.dataset.name || "this campaign"
 );
 break;

 default:
 console.warn(
 `Unknown campaign table action: ${action}`
 );
 }
}


/*
 * Create and update campaign
 */

function openCreateDialog() {
 resetCampaignFormDialog();

 elements.campaignFormEyebrow.textContent =
 "New campaign";

 elements.campaignFormTitle.textContent =
 "Create campaign";

 elements.campaignSubmitButton.textContent =
 "Create campaign";

 elements.campaignFormDialog.showModal();
 elements.campaignName.focus();
}


async function openEditDialog(campaignId) {
 resetCampaignFormDialog();

 elements.campaignFormEyebrow.textContent =
 "Loading campaign";

 elements.campaignFormTitle.textContent =
 "Edit campaign";

 setButtonLoading(
 elements.campaignSubmitButton,
 true,
 "Loading…"
 );

 elements.campaignFormDialog.showModal();

 try {
 const payload = await apiRequest(
 `${CAMPAIGN_API_URL}${campaignId}/`
 );

 const campaign = payload.data;

 if (campaign.status !== "draft") {
 throw new Error(
 "Only draft campaigns can be edited."
 );
 }

 elements.campaignId.value = campaign.id;
 elements.campaignName.value = campaign.name;
 elements.campaignSubject.value = campaign.subject;
 elements.campaignBodyTemplate.value =
 campaign.body_template;

 elements.campaignFormEyebrow.textContent =
 "Edit draft campaign";

 elements.campaignFormTitle.textContent =
 "Update campaign";

 setButtonLoading(
 elements.campaignSubmitButton,
 false,
 "Save changes"
 );

 elements.campaignName.focus();
 } catch (error) {
 setButtonLoading(
 elements.campaignSubmitButton,
 false,
 "Save changes"
 );

 showMessage(
 elements.campaignFormError,
 formatError(error)
 );
 }
}


async function submitCampaignForm(event) {
 event.preventDefault();

 if (!elements.campaignForm.checkValidity()) {
 elements.campaignForm.reportValidity();
 return;
 }

 const campaignId = elements.campaignId.value;
 const isEdit = Boolean(campaignId);

 const requestBody = {
 name: elements.campaignName.value.trim(),
 subject: elements.campaignSubject.value.trim(),
 body_template:
 elements.campaignBodyTemplate.value.trim(),
 };

 hideMessage(elements.campaignFormError);

 setButtonLoading(
 elements.campaignSubmitButton,
 true,
 isEdit ? "Saving…" : "Creating…"
 );

 try {
 await apiRequest(
 isEdit
 ? `${CAMPAIGN_API_URL}${campaignId}/`
 : CAMPAIGN_API_URL,
 {
 method: isEdit ? "PATCH" : "POST",
 body: requestBody,
 }
 );

 elements.campaignFormDialog.close();

 showToast(
 isEdit
 ? "Campaign updated successfully."
 : "Campaign created successfully.",
 "success"
 );

 state.page = 1;

 await Promise.all([
 loadCampaigns(),
 loadStatusCounts(),
 ]);
 } catch (error) {
 showMessage(
 elements.campaignFormError,
 formatError(error)
 );
 } finally {
 setButtonLoading(
 elements.campaignSubmitButton,
 false,
 isEdit ? "Save changes" : "Create campaign"
 );
 }
}


function resetCampaignFormDialog() {
 elements.campaignForm.reset();
 elements.campaignId.value = "";

 elements.campaignFormEyebrow.textContent =
 "New campaign";

 elements.campaignFormTitle.textContent =
 "Create campaign";

 setButtonLoading(
 elements.campaignSubmitButton,
 false,
 "Create campaign"
 );

 hideMessage(elements.campaignFormError);
}


/*
 * Campaign details
 */

async function openCampaignDetail(campaignId) {
 resetCampaignDetailDialog();

 elements.detailName.textContent = "Loading campaign…";
 elements.campaignDetailContent.classList.add("hidden");
 elements.campaignDetailDialog.showModal();

 try {
 const payload = await apiRequest(
 `${CAMPAIGN_API_URL}${campaignId}/`
 );

 renderCampaignDetail(payload.data);
 } catch (error) {
 elements.detailName.textContent = "Campaign details";

 showMessage(
 elements.campaignDetailError,
 formatError(error)
 );
 }
}


function renderCampaignDetail(campaign) {
 elements.detailName.textContent =
 campaign.name || "Campaign";

 elements.detailId.textContent =
 campaign.id || "—";

 renderStatusBadge(
 elements.detailStatus,
 campaign.status
 );

 elements.detailSubject.textContent =
 campaign.subject || "—";

 elements.detailBodyTemplate.textContent =
 campaign.body_template || "—";

 elements.detailCreatedAt.textContent =
 formatDate(campaign.created_at);

 elements.detailUpdatedAt.textContent =
 formatDate(campaign.updated_at);

 elements.detailStartedAt.textContent =
 formatDate(campaign.started_at);

 elements.detailCompletedAt.textContent =
 formatDate(campaign.completed_at);

 elements.detailFailedAt.textContent =
 formatDate(campaign.failed_at);

 elements.detailCancelledAt.textContent =
 formatDate(campaign.cancelled_at);

 elements.detailFailureReason.textContent =
 campaign.failure_reason || "—";

 elements.campaignDetailContent.classList.remove("hidden");
}


function renderStatusBadge(container, status) {
 container.replaceChildren();

 const badge = document.createElement("span");
 const normalizedStatus = status || "unknown";

 badge.className =
 `status-badge status-${normalizedStatus}`;

 badge.textContent = normalizedStatus;

 container.appendChild(badge);
}


function resetCampaignDetailDialog() {
 hideMessage(elements.campaignDetailError);

 elements.campaignDetailContent.classList.remove("hidden");

 elements.detailName.textContent = "Campaign";
 elements.detailId.textContent = "—";
 elements.detailStatus.textContent = "—";
 elements.detailSubject.textContent = "—";
 elements.detailBodyTemplate.textContent = "—";
 elements.detailCreatedAt.textContent = "—";
 elements.detailUpdatedAt.textContent = "—";
 elements.detailStartedAt.textContent = "—";
 elements.detailCompletedAt.textContent = "—";
 elements.detailFailedAt.textContent = "—";
 elements.detailCancelledAt.textContent = "—";
 elements.detailFailureReason.textContent = "—";
}


/*
 * Delete campaign
 */

function openDeleteDialog(campaignId, campaignName) {
 state.deleteCampaignId = campaignId;

 elements.deleteCampaignName.textContent =
 campaignName || "this campaign";

 hideMessage(elements.deleteError);

 elements.deleteDialog.showModal();
 elements.confirmDeleteButton.focus();
}


async function deleteCampaign() {
 if (!state.deleteCampaignId) {
 showMessage(
 elements.deleteError,
 "No campaign was selected for deletion."
 );

 return;
 }

 hideMessage(elements.deleteError);

 setButtonLoading(
 elements.confirmDeleteButton,
 true,
 "Deleting…"
 );

 try {
 await apiRequest(
 `${CAMPAIGN_API_URL}${state.deleteCampaignId}/`,
 {
 method: "DELETE",
 }
 );

 elements.deleteDialog.close();

 /*
 * If the final campaign on a page was deleted, return to
 * the previous page before reloading the campaign list.
 */
 if (
 state.visibleCampaignCount === 1 &&
 state.page > 1
 ) {
 state.page -= 1;
 }

 showToast(
 "Campaign deleted successfully.",
 "success"
 );

 await Promise.all([
 loadCampaigns(),
 loadStatusCounts(),
 ]);
 } catch (error) {
 showMessage(
 elements.deleteError,
 formatError(error)
 );
 } finally {
 setButtonLoading(
 elements.confirmDeleteButton,
 false,
 "Delete campaign"
 );
 }
}


function resetDeleteDialog() {
 state.deleteCampaignId = null;

 elements.deleteCampaignName.textContent = "";

 hideMessage(elements.deleteError);

 setButtonLoading(
 elements.confirmDeleteButton,
 false,
 "Delete campaign"
 );
}


/*
 * Error formatting
 */

function formatError(error) {
 if (!error) {
 return "An unexpected error occurred.";
 }

 const detailMessages = flattenErrorDetails(
 error.details
 );

 if (detailMessages.length > 0) {
 return detailMessages.join(" ");
 }

 return (
 error.message ||
 "The request could not be completed."
 );
}


function flattenErrorDetails(
 details,
 parentField = ""
) {
 if (details === null || details === undefined) {
 return [];
 }

 if (
 typeof details === "string" ||
 typeof details === "number" ||
 typeof details === "boolean"
 ) {
 const prefix = parentField
 ? `${humanize(parentField)}: `
 : "";

 return [`${prefix}${String(details)}`];
 }

 if (Array.isArray(details)) {
 return details.flatMap(function (item) {
 return flattenErrorDetails(item, parentField);
 });
 }

 if (typeof details === "object") {
 return Object.entries(details).flatMap(
 function ([field, value]) {
 const normalizedField =
 field === "non_field_errors" ||
 field === "detail"
 ? parentField
 : field;

 return flattenErrorDetails(
 value,
 normalizedField
 );
 }
 );
 }

 return [];
}


/*
 * UI utility functions
 */

function getCookie(name) {
 const cookies = document.cookie
 ? document.cookie.split(";")
 : [];

 for (const cookieItem of cookies) {
 const cookie = cookieItem.trim();

 if (cookie.startsWith(`${name}=`)) {
 return decodeURIComponent(
 cookie.substring(name.length + 1)
 );
 }
 }

 return "";
}


function formatDate(value) {
 if (!value) {
 return "—";
 }

 const date = new Date(value);

 if (Number.isNaN(date.getTime())) {
 return String(value);
 }

 return new Intl.DateTimeFormat(
 undefined,
 {
 dateStyle: "medium",
 timeStyle: "short",
 }
 ).format(date);
}


function humanize(value) {
 return String(value)
 .replace(/_/g, " ")
 .replace(/\b\w/g, function (letter) {
 return letter.toUpperCase();
 });
}


function escapeHtml(value) {
 return String(value ?? "")
 .replace(/&/g, "&amp;")
 .replace(/</g, "&lt;")
 .replace(/>/g, "&gt;")
 .replace(/"/g, "&quot;")
 .replace(/'/g, "&#039;");
}


function setButtonLoading(
 button,
 isLoading,
 text
) {
 button.disabled = isLoading;
 button.textContent = text;
 button.setAttribute(
 "aria-busy",
 String(isLoading)
 );
}


function showMessage(element, message) {
 element.textContent = message;
 element.classList.remove("hidden");
}


function hideMessage(element) {
 element.textContent = "";
 element.classList.add("hidden");
}


function showToast(message, type = "success") {
 if (state.toastTimeoutId) {
 window.clearTimeout(state.toastTimeoutId);
 }

 elements.toast.textContent = message;
 elements.toast.className = `toast toast-${type}`;
 elements.toast.classList.remove("hidden");

 state.toastTimeoutId = window.setTimeout(
 function () {
 elements.toast.classList.add("hidden");
 state.toastTimeoutId = null;
 },
 3500
 );
}