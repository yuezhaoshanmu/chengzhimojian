// utils/api.js - 网络请求封装
const app = getApp()

/**
 * 统一请求封装
 * @param {string} url - 请求路径（不含baseUrl）
 * @param {string} method - 请求方法
 * @param {object} data - 请求数据
 */
function request(url, method, data) {
    return new Promise((resolve, reject) => {
        const header = {
            'Content-Type': 'application/json'
        }
        // 添加认证token
        const token = app.globalData.token || wx.getStorageSync('token')
        if (token) {
            header['Authorization'] = 'Bearer ' + token
        }

        wx.request({
            url: app.globalData.baseUrl + url,
            method: method,
            data: data,
            header: header,
            timeout: 30000,
            success(res) {
                if (res.statusCode === 401) {
                    // token失效，跳转登录页
                    app.logout()
                    wx.redirectTo({ url: '/pages/login/index' })
                    wx.showToast({ title: '登录已过期，请重新登录', icon: 'none' })
                    reject(new Error('未授权'))
                    return
                }
                if (res.data.code === 0) {
                    resolve(res.data.data)
                } else {
                    const msg = res.data.message || res.data.msg || '请求失败'
                    wx.showToast({ title: msg, icon: 'none' })
                    reject(new Error(msg))
                }
            },
            fail(err) {
                wx.showToast({ title: '网络异常，请稍后重试', icon: 'none' })
                reject(err)
            }
        })
    })
}

// GET请求
function get(url, params) {
    return request(url, 'GET', params)
}

// POST请求
function post(url, data) {
    return request(url, 'POST', data)
}

// PUT请求
function put(url, data) {
    return request(url, 'PUT', data)
}

// DELETE请求
function del(url) {
    return request(url, 'DELETE', null)
}

/**
 * 文件上传
 * @param {string} url - 上传路径
 * @param {string} filePath - 本地文件路径
 * @param {string} name - 文件对应的key
 * @param {object} formData - 额外表单数据
 */
function upload(url, filePath, name, formData) {
    return new Promise((resolve, reject) => {
        const token = app.globalData.token || wx.getStorageSync('token')
        const header = {}
        if (token) {
            header['Authorization'] = 'Bearer ' + token
        }

        wx.uploadFile({
            url: app.globalData.baseUrl + url,
            filePath: filePath,
            name: name || 'image',
            formData: formData || {},
            header: header,
            success(res) {
                const data = JSON.parse(res.data)
                if (data.code === 0) {
                    resolve(data.data)
                } else {
                    const msg = data.message || data.msg || '上传失败'
                    wx.showToast({ title: msg, icon: 'none' })
                    reject(new Error(msg))
                }
            },
            fail(err) {
                wx.showToast({ title: '上传失败', icon: 'none' })
                reject(err)
            }
        })
    })
}

/**
 * 拼接图片完整URL
 * 后端返回相对路径如 uploads/products/xxx.jpg，前端拼接为完整URL
 * @param {string} path - 相对路径或已有完整URL
 */
function getImageUrl(path) {
    if (!path) return ''
    if (path.startsWith('http')) return path
    // baseUrl 格式: http://127.0.0.1:5000/api，图片需要去掉 /api 部分
    var base = app.globalData.baseUrl || ''
    var host = base.replace(/\/api\/?$/, '')
    return host + '/' + path.replace(/^\//, '')
}

module.exports = {
    get,
    post,
    put,
    del,
    upload,
    getImageUrl
}
