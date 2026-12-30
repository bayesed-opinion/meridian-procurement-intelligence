import { apiClient } from './client'

// An <audio> element cannot send the sign-in token, so the file is fetched
// first and played from memory. Paths from the API start with /api/v1.
export async function loadAudio(path: string): Promise<string> {
  const { data } = await apiClient.get<Blob>(path.replace(/^\/api\/v1/, ''), {
    responseType: 'blob',
  })
  return URL.createObjectURL(data)
}
