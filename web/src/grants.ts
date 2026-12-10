export const grantLabels = { read: '读取', review: '评审', export: '导出' }

export interface Grant {
  id: string
  subject: string
  action: keyof typeof grantLabels
  scope: string[]
  digest: string
  expires: string
  revoked: boolean
}
