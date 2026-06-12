// pages/farmer/messages/index.js - 消息通知
Page({
    data: {
        tabs: ['订单提醒', '设备告警', '运维进度', '平台公告'],
        currentTab: 0,
        messages: [],
        allMessages: {
            order: [
                { id: 'MSG001', title: '新订单通知', content: '广州鲜果贸易向您下单赣南脐橙·精品果500kg，请及时确认', time: '2026-06-01 14:30', type: 'order', read: false },
                { id: 'MSG002', title: '订单已发货', content: '深圳果品批发订单(ORD20260530003)已确认发货', time: '2026-05-30 10:15', type: 'order', read: true },
                { id: 'MSG003', title: '订单完成', content: '上海生鲜超市订单(ORD20260528005)已完成签收', time: '2026-05-28 16:40', type: 'order', read: true }
            ],
            device: [
                { id: 'MSG004', title: '温湿度传感器异常', content: '1号地块温湿度传感器数据异常，温度读数偏差超过5°C，请及时检查', time: '2026-06-01 08:20', type: 'device', read: false },
                { id: 'MSG005', title: '监控摄像头离线', content: '主路口监控摄像头已离线超过2小时，请检查网络连接', time: '2026-05-28 09:00', type: 'device', read: false },
                { id: 'MSG006', title: '土壤检测仪电量低', content: '2号地块土壤检测仪电量低于20%，请及时更换电池', time: '2026-05-27 15:30', type: 'device', read: true }
            ],
            repair: [
                { id: 'MSG007', title: '报修工单已派单', content: '您提交的1号地块温湿度传感器报修工单已派发给运维工程师张工，预计6月3日上门维修', time: '2026-06-01 11:00', type: 'repair', read: false },
                { id: 'MSG008', title: '报修工单处理中', content: '主路口监控摄像头报修工单正在处理中，运维工程师李工已到达现场', time: '2026-05-29 14:20', type: 'repair', read: true },
                { id: 'MSG009', title: '报修工单已完成', content: '3号地块智能灌溉阀报修工单已修复完成，请确认设备运行正常', time: '2026-05-21 09:30', type: 'repair', read: true }
            ],
            notice: [
                { id: 'MSG010', title: '赣南脐橙产销对接会通知', content: '2026年赣南脐橙产销对接会将于6月15日在信丰县举办，欢迎农户报名参加', time: '2026-06-02 09:00', type: 'notice', read: false },
                { id: 'MSG011', title: '系统维护通知', content: '平台将于6月5日凌晨2:00-4:00进行系统维护升级，届时部分功能暂不可用', time: '2026-06-01 18:00', type: 'notice', read: true },
                { id: 'MSG012', title: '脐橙种植技术培训', content: '赣南脐橙夏季管理技术培训课程已上线，点击查看详情', time: '2026-05-25 10:00', type: 'notice', read: true }
            ]
        }
    },

    onLoad() {
        this.switchTab({ currentTarget: { dataset: { index: 0 } } })
    },

    switchTab(e) {
        const index = e.currentTarget.dataset.index
        const keys = ['order', 'device', 'repair', 'notice']
        this.setData({
            currentTab: index,
            messages: this.data.allMessages[keys[index]] || []
        })
    },

    onMessageTap(e) {
        const id = e.currentTarget.dataset.id
        const messages = this.data.messages
        const msg = messages.find(item => item.id === id)
        if (msg && !msg.read) {
            const idx = messages.findIndex(item => item.id === id)
            messages[idx].read = true
            this.setData({ messages })
        }
    }
})
