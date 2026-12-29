import { http } from './http'
import type {
  Account,
  AccountPatch,
  AccountPayload,
  AccountWork,
  AccountWorksResponse,
  WorkInput,
} from './types'

export async function listAccounts(): Promise<Account[]> {
  const { data } = await http.get<Account[]>('/accounts')
  return data
}

export async function createAccount(payload: AccountPayload): Promise<Account> {
  const { data } = await http.post<Account>('/accounts', payload)
  return data
}

export async function getAccount(id: number): Promise<Account> {
  const { data } = await http.get<Account>(`/accounts/${id}`)
  return data
}

export async function updateAccount(id: number, payload: AccountPatch): Promise<Account> {
  const { data } = await http.put<Account>(`/accounts/${id}`, payload)
  return data
}

export async function listWorks(accountId: number): Promise<AccountWork[]> {
  const { data } = await http.get<AccountWork[]>(`/accounts/${accountId}/works`)
  return data
}

export async function addWorks(
  accountId: number,
  works: WorkInput[],
): Promise<AccountWorksResponse> {
  const { data } = await http.post<AccountWorksResponse>(
    `/accounts/${accountId}/works`,
    works,
  )
  return data
}

export async function deleteWork(
  accountId: number,
  workId: number,
): Promise<{ deleted: number; derived_tags: string[] }> {
  const { data } = await http.delete<{ deleted: number; derived_tags: string[] }>(
    `/accounts/${accountId}/works/${workId}`,
  )
  return data
}
