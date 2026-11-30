import { apiRequest } from './apiClient'

export async function getImports() {
  const data = await apiRequest('/imports/')

  return data.imports
}

export async function deleteImport(importId) {
  return apiRequest(`/imports/${importId}/`, {
    method: 'DELETE',
  })
}
