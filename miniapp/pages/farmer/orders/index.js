// pages/farmer/orders/index.js - 农户订单管理
const api = require('../../../utils/api.js')

Page({
    data: {
        tabs: ['待确认', '待发货', '已完成', '已取消'],
        currentTab: 0,
        orders: [],
        allOrders: {
            pending: [
                { id: 'ORD20260601001', buyerName: '广州鲜果贸易', product: '赣南脐橙·精品果', quantity: '500kg', amount: '¥4,500', unitPrice: '9.0元/kg', status: '待确认', statusType: 'warning', date: '2026-06-01', address: '广州市白云区增槎路果品批发市场' },
                { id: 'ORD20260602002', buyerName: '东莞果品配送', product: '赣南脐橙·统货', quantity: '800kg', amount: '¥5,600', unitPrice: '7.0元/kg', status: '待确认', statusType: 'warning', date: '2026-06-02', address: '东莞市万江街道水果批发中心' }
            ],
            shipping: [
                { id: 'ORD20260530003', buyerName: '深圳果品批发', product: '赣南脐橙·统货', quantity: '1000kg', amount: '¥7,200', unitPrice: '7.2元/kg', status: '待发货', statusType: 'primary', date: '2026-05-30', address: '深圳市布吉农产品批发市场' },
                { id: 'ORD20260529004', buyerName: '佛山生鲜连锁', product: '赣南脐橙·特级果', quantity: '300kg', amount: '¥3,900', unitPrice: '13.0元/kg', status: '待发货', statusType: 'primary', date: '2026-05-29', address: '佛山市南海区里水水果市场' }
            ],
            completed: [
                { id: 'ORD20260528005', buyerName: '上海生鲜超市', product: '赣南脐橙·特级果', quantity: '300kg', amount: '¥3,600', unitPrice: '12.0元/kg', status: '已完成', statusType: 'success', date: '2026-05-28', address: '上海市浦东新区御桥水果批发' },
                { id: 'ORD20260520006', buyerName: '北京果品公司', product: '赣南脐橙·精品果', quantity: '2000kg', amount: '¥18,000', unitPrice: '9.0元/kg', status: '已完成', statusType: 'success', date: '2026-05-20', address: '北京市丰台区新发地农产品批发市场' },
                { id: 'ORD20260515007', buyerName: '武汉鲜果汇', product: '赣南脐橙·统货', quantity: '1500kg', amount: '¥10,500', unitPrice: '7.0元/kg', status: '已完成', statusType: 'success', date: '2026-05-15', address: '武汉市白沙洲农副产品大市场' }
            ],
            cancelled: [
                { id: 'ORD20260510008', buyerName: '长沙果品贸易', product: '赣南脐橙·精品果', quantity: '600kg', amount: '¥5,400', unitPrice: '9.0元/kg', status: '已取消', statusType: 'danger', date: '2026-05-10', address: '长沙市红星农副产品大市场' }
            ]
        },
        showDetail: false,
        currentOrder: null
    },

    onLoad() {
        this.switchTab({ currentTarget: { dataset: { index: 0 } } })
    },

    switchTab(e) {
        const index = e.currentTarget.dataset.index
        const keys = ['pending', 'shipping', 'completed', 'cancelled']
        this.setData({
            currentTab: index,
            orders: this.data.allOrders[keys[index]] || []
        })
    },

    onOrderTap(e) {
        const id = e.currentTarget.dataset.id
        const allList = [].concat(
            this.data.allOrders.pending,
            this.data.allOrders.shipping,
            this.data.allOrders.completed,
            this.data.allOrders.cancelled
        )
        const order = allList.find(item => item.id === id)
        if (order) {
            this.setData({ showDetail: true, currentOrder: order })
        }
    },

    closeDetail() {
        this.setData({ showDetail: false, currentOrder: null })
    },

    onConfirmOrder() {
        wx.showModal({
            title: '确认接单',
            content: '确定接受该订单吗？',
            success: (res) => {
                if (res.confirm) {
                    wx.showToast({ title: '已确认接单', icon: 'success' })
                    this.closeDetail()
                }
            }
        })
    },

    onRejectOrder() {
        wx.showModal({
            title: '拒绝订单',
            content: '确定拒绝该订单吗？',
            success: (res) => {
                if (res.confirm) {
                    wx.showToast({ title: '已拒绝订单', icon: 'none' })
                    this.closeDetail()
                }
            }
        })
    },

    onShipOrder() {
        wx.showModal({
            title: '确认发货',
            content: '确定已发货吗？',
            success: (res) => {
                if (res.confirm) {
                    wx.showToast({ title: '已确认发货', icon: 'success' })
                    this.closeDetail()
                }
            }
        })
    },

    preventBubble() {
        // 阻止冒泡
    }
})
