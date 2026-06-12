Component({
    properties: {
        // 导航栏标题
        title: {
            type: String,
            value: ''
        },
        // 导航栏背景色
        bgColor: {
            type: String,
            value: '#ffffff'
        },
        // 导航栏文字和图标颜色
        textColor: {
            type: String,
            value: '#333333'
        },
        // 是否显示返回按钮
        showBack: {
            type: Boolean,
            value: true
        }
    },

    data: {
        // 状态栏高度
        statusBarHeight: 0,
        // 导航栏高度（不含状态栏）
        navBarHeight: 44
    },

    lifetimes: {
        attached() {
            // 获取系统信息，计算状态栏高度
            const sysInfo = wx.getSystemInfoSync()
            this.setData({
                statusBarHeight: sysInfo.statusBarHeight || 20
            })
        }
    },

    methods: {
        // 返回上一页，如果没有上一页则跳转到农户首页
        back() {
            const pages = getCurrentPages()
            if (pages.length > 1) {
                wx.navigateBack()
            } else {
                wx.switchTab({
                    url: '/pages/farmer/index/index'
                })
            }
        }
    }
})
