import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

export function generateConfig(data) {
  return api.post('/generate', data)
}

export function getDeviceModels() {
  return api.get('/device-models')
}

export function getScenes() {
  return api.get('/scenes')
}

export function getTemplateInfo() {
  return api.get('/templates/info')
}

export function getPrecheckCommands(data) {
  return api.post('/precheck/commands', data)
}

export function getPostcheckCommands(data) {
  return api.post('/postcheck/commands', data)
}

export function evaluatePrecheck(data) {
  return api.post('/precheck/evaluate', data)
}

export function evaluatePostcheck(data) {
  return api.post('/postcheck/evaluate', data)
}

export function createChangeTicket(data) {
  return api.post('/change-tickets', data)
}

export function getChangeTicket(ticketId) {
  return api.get(`/change-tickets/${ticketId}`)
}

export function transitionChangeTicket(ticketId, data) {
  return api.post(`/change-tickets/${ticketId}/transition`, data)
}

export function listChangeTickets(params = {}) {
  return api.get('/change-tickets', { params })
}

export function getChangeTicketEvidence(ticketId) {
  return api.get(`/change-tickets/${ticketId}/evidence`)
}

export function planPairBundle(data) {
  return api.post('/pair-bundles/plan', data)
}

export function createPairBundleTicket(data) {
  return api.post('/pair-bundles/tickets', data)
}

export function getPairBundleTicket(ticketId) {
  return api.get(`/pair-bundles/tickets/${ticketId}`)
}

export function completePairBundleStep(ticketId, stepNo, data) {
  return api.post(`/pair-bundles/tickets/${ticketId}/steps/${stepNo}/complete`, data)
}

export function retryPairBundleStep(ticketId, stepNo, data) {
  return api.post(`/pair-bundles/tickets/${ticketId}/steps/${stepNo}/retry`, data)
}
