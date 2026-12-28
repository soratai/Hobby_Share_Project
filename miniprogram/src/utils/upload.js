import { getUploadPolicy } from '../api/travel'

function uploadToOss(filePath, policy) {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: policy.host,
      filePath,
      name: 'file',
      formData: {
        key: policy.key,
        policy: policy.policy,
        OSSAccessKeyId: policy.access_key_id,
        signature: policy.signature,
        success_action_status: '200',
      },
      success: (res) => {
        if (res.statusCode >= 200 && res.statusCode < 300) {
          resolve(policy.public_url)
          return
        }
        reject(new Error('图片上传失败，请检查 OSS 配置'))
      },
      fail: (error) => {
        reject(new Error((error && error.errMsg) || '图片上传失败'))
      },
    })
  })
}

export function chooseAndUploadImages({ count = 1 } = {}) {
  return new Promise((resolve, reject) => {
    uni.chooseImage({
      count,
      sizeType: ['compressed'],
      sourceType: ['album', 'camera'],
      success: async (res) => {
        try {
          const urls = []
          for (const filePath of res.tempFilePaths) {
            const rawName = String(filePath).split('/').pop() || 'photo.jpg'
            const filename = rawName.split('?')[0].includes('.')
              ? rawName.split('?')[0]
              : `${rawName.split('?')[0] || 'photo'}.jpg`
            const policy = await getUploadPolicy(filename)
            urls.push(await uploadToOss(filePath, policy))
          }
          resolve(urls)
        } catch (error) {
          reject(error)
        }
      },
      fail: (error) => {
        const message = (error && error.errMsg) || ''
        if (message.includes('cancel')) {
          reject(new Error('已取消选择图片'))
          return
        }
        reject(new Error(message || '选择图片失败'))
      },
    })
  })
}
