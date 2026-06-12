// components/custom-tabbar/index.js
const auth = require('../../utils/auth.js')

// SVG data URI generator
function svgToDataUrl(svgStr) {
    return 'data:image/svg+xml,' + encodeURIComponent(svgStr)
}

// SVG icon templates - 24x24 viewBox, 2px stroke, outline style
const ICONS = {
    // 首页 - 简约房子
    home: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg>`,

    // AI检测 - 简约相机/镜头
    camera: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>`,

    // 我的果园 - 简约树叶
    leaf: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M11 20A7 7 0 0 1 9.8 6.9C15.5 4.9 17 3.5 19 2c1 2 2 4.5 2 8 0 5.5-4.78 10-10 10z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/></svg>`,

    // 个人中心 - 简约人像
    person: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>`,

    // 货源市场 - 简约购物袋
    shoppingBag: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M6 2L3 6v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V6l-3-4z"/><line x1="3" y1="6" x2="21" y2="6"/><path d="M16 10a4 4 0 0 1-8 0"/></svg>`,

    // 订单管理 - 简约文档/订单
    document: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>`,

    // 数据看板 - 简约柱状图
    barChart: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>`,

    // 设备监控 - 简约显示器
    monitor: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="20" height="14" rx="2" ry="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/></svg>`,

    // 工单管理 - 简约扳手/工具
    wrench: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>`,

    // 运维巡检 - 简约盾牌/勾选
    shieldCheck: (color) => `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="${color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>`
}

// 各角色选中态颜色
const ROLE_COLORS = {
    farmer: '#E67922',
    buyer: '#1A73E8',
    merchant: '#E67922',
    tech: '#E67922'
}

const INACTIVE_COLOR = '#BBBBBB'
const INACTIVE_COLOR_TECH = '#5A6B7F'

// 各角色的Tab配置
const TAB_CONFIG = {
    farmer: [
        { pagePath: '/pages/farmer/index/index', text: '首页', iconName: 'home' },
        { pagePath: '/pages/farmer/detect/index', text: '快速检测', iconName: 'camera' },
        { pagePath: '/pages/farmer/orchard/index', text: '我的果园', iconName: 'leaf' },
        { pagePath: '/pages/farmer/profile/index', text: '个人中心', iconName: 'person' }
    ],
    buyer: [
        { pagePath: '/pages/buyer/index/index', text: '货源市场', iconName: 'shoppingBag' },
        { pagePath: '/pages/buyer/orders/index', text: '订单管理', iconName: 'document' },
        { pagePath: '/pages/buyer/stats/index', text: '数据看板', iconName: 'barChart' },
        { pagePath: '/pages/buyer/profile/index', text: '个人中心', iconName: 'person' }
    ],
    merchant: [
        { pagePath: '/pages/buyer/index/index', text: '货源市场', iconName: 'shoppingBag' },
        { pagePath: '/pages/buyer/orders/index', text: '订单管理', iconName: 'document' },
        { pagePath: '/pages/buyer/stats/index', text: '数据看板', iconName: 'barChart' },
        { pagePath: '/pages/buyer/profile/index', text: '个人中心', iconName: 'person' }
    ],
    tech: [
        { pagePath: '/pages/tech/devices/index', text: '设备监控', iconName: 'monitor' },
        { pagePath: '/pages/tech/workorders/index', text: '工单管理', iconName: 'wrench' },
        { pagePath: '/pages/tech/inspection/index', text: '运维巡检', iconName: 'shieldCheck' },
        { pagePath: '/pages/tech/profile/index', text: '个人中心', iconName: 'person' }
    ]
}

Component({
    data: {
        selected: 0,
        list: [],
        role: 'farmer',
        activeColor: '#4CAF50'
    },

    lifetimes: {
        attached() {
            this.init()
        }
    },

    methods: {
        init() {
            const userInfo = auth.getUserInfo()
            const role = userInfo ? userInfo.role : 'farmer'
            const tabConfig = TAB_CONFIG[role] || TAB_CONFIG.farmer
            const activeColor = ROLE_COLORS[role] || ROLE_COLORS.farmer

            // 为每个tab生成选中/未选中态的SVG data URI
            const inactiveColor = role === 'tech' ? INACTIVE_COLOR_TECH : INACTIVE_COLOR
            const list = tabConfig.map(item => ({
                ...item,
                iconNormal: svgToDataUrl(ICONS[item.iconName](inactiveColor)),
                iconActive: svgToDataUrl(ICONS[item.iconName](activeColor))
            }))

            this.setData({ list, role, activeColor })

            // 根据当前页面路径设置选中项
            const pages = getCurrentPages()
            const currentPage = pages[pages.length - 1]
            const currentPath = '/' + currentPage.route
            const selectedIndex = list.findIndex(item => item.pagePath === currentPath)
            if (selectedIndex !== -1) {
                this.setData({ selected: selectedIndex })
            }
        },

        switchTab(e) {
            const index = e.currentTarget.dataset.index
            const item = this.data.list[index]
            this.setData({ selected: index })
            // 使用 reLaunch 而非 switchTab，确保三端所有页面均可跳转
            wx.reLaunch({ url: item.pagePath })
        }
    }
})
