/**
 * Data Ingestion API client for Data Hub
 */

import { http } from '../http'
import type { DataImportJob, ImportJobType } from '@/types/import-jobs'

const BASE_PATH = '/data-ingestion'

export async function uploadCSV(
  file: File,
  importType: ImportJobType
): Promise<DataImportJob> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await http.post<DataImportJob>(
    `${BASE_PATH}/csv?import_type=${importType}`,
    formData,
    {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    }
  )

  return response.data
}

export async function listImportJobs(
  limit: number = 100,
  offset: number = 0
): Promise<DataImportJob[]> {
  const response = await http.get<DataImportJob[]>(
    `${BASE_PATH}/jobs?limit=${limit}&offset=${offset}`
  )

  return Array.isArray(response.data) ? response.data : []
}

export async function getImportJob(jobId: string): Promise<DataImportJob> {
  const response = await http.get<DataImportJob>(`${BASE_PATH}/jobs/${jobId}`)

  return response.data
}
