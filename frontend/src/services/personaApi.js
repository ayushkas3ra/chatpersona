import { apiRequest } from './apiClient'

export async function uploadChat(file, consent) {
  const formData = new FormData()

  formData.append('file', file)
  formData.append('consent', String(consent))

  return apiRequest('/uploads/', {
    method: 'POST',
    body: formData,
  })
}

export async function getPersonas() {
  const data = await apiRequest('/personas/')

  return data.personas
}

export async function deletePersona(personaId) {
  return apiRequest(`/personas/${personaId}/`, {
    method: 'DELETE',
  })
}
