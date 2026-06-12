// pages/buyer/orders/index.js — 订单管理
const api = require('../../../utils/api.js')

Page({
  data: {
    subTab: 'all',
    statusTabs: [],
    orders: [],
    filteredOrders: []
  },

  onShow() {
    if (typeof this.getTabBar === 'function' && this.getTabBar()) this.getTabBar().init()
    this.loadOrders()
  },

  loadOrders() {
    const orders = [
      { id: 1, orderNo: 'PO20260607001', product: '纽荷尔脐橙', origin: '信丰县', variety: '优等果', quantity: 500, price: 5.8, total: '2,900', status: 'pending_pay', statusLabel: '待付款', statusClass: 'status-pending-pay', time: '2026-06-07 10:30', image: api.getImageUrl('uploads/products/premium.jpg') },
      { id: 2, orderNo: 'PO20260606002', product: '赣南脐橙', origin: '安远县', variety: '中等果', quantity: 800, price: 3.9, total: '3,120', status: 'pending_ship', statusLabel: '待确认', statusClass: 'status-pending-ship', time: '2026-06-06 14:20', image: api.getImageUrl('uploads/products/source1.jpg') },
      { id: 3, orderNo: 'PO20260605003', product: '有机脐橙', origin: '寻乌县', variety: '优等果', quantity: 300, price: 8.5, total: '2,550', status: 'pending_receive', statusLabel: '待收货', statusClass: 'status-pending-receive', time: '2026-06-05 09:15', image: api.getImageUrl('uploads/products/goods1.jpg') },
      { id: 4, orderNo: 'PO20260603004', product: '脐橙', origin: '瑞金市', variety: '次果', quantity: 1200, price: 2.8, total: '3,360', status: 'completed', statusLabel: '已完成', statusClass: 'status-completed', time: '2026-06-03 16:45', image: api.getImageUrl('uploads/products/source2.jpg') }
    ]

    const counts = { all: orders.length, pending_pay: 0, pending_ship: 0, pending_receive: 0, completed: 0 }
    orders.forEach(o => { if (counts[o.status] !== undefined) counts[o.status]++ })

    this.setData({
      orders,
      statusTabs: [
        { key: 'all', label: '全部', count: 0 },
        { key: 'pending_pay', label: '待付款', count: counts.pending_pay },
        { key: 'pending_ship', label: '待确认', count: counts.pending_ship },
        { key: 'completed', label: '已完成', count: 0 }
      ],
      subTab: 'all'
    }, () => this.filterOrders())
  },

  onSubTab(e) {
    this.setData({ subTab: e.currentTarget.dataset.tab }, () => this.filterOrders())
  },

  filterOrders() {
    const filtered = this.data.subTab === 'all' ? this.data.orders : this.data.orders.filter(o => o.status === this.data.subTab)
    this.setData({ filteredOrders: filtered })
  },

  onPay(e) { wx.showToast({ title: '跳转支付', icon: 'none' }) },
  onCancelOrder(e) { wx.showModal({ title: '确认取消', content: '确定取消该订单？', success: r => { if (r.confirm) wx.showToast({ title: '已取消', icon: 'success' }) } }) },
  onRemindShip(e) { wx.showToast({ title: '已提醒发货', icon: 'success' }) },
  onConfirmReceive(e) { wx.showToast({ title: '已确认收货', icon: 'success' }) },
  onReorder(e) { wx.showToast({ title: '已加入采购单', icon: 'success' }) }
})