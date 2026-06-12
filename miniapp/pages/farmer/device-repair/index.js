// pages/farmer/device-repair/index.js - 设备报修
Page({
    data: {
        devices: [
            { id: 'DEV001', name: '1号地块·温湿度传感器', type: 'sensor' },
            { id: 'DEV002', name: '2号地块·土壤检测仪', type: 'sensor' },
            { id: 'DEV003', name: '主路口·监控摄像头', type: 'camera' },
            { id: 'DEV004', name: '3号地块·智能灌溉阀', type: 'valve' },
            { id: 'DEV005', name: '果园入口·气象站', type: 'station' }
        ],
        selectedDevice: '',
        selectedDeviceName: '',
        showDevicePicker: false,
        faultDesc: '',
        photos: [],
        maxPhotos: 3,
        repairRecords: [
            { id: 'RPR20260601001', deviceName: '1号地块·温湿度传感器', fault: '数据异常，温度读数偏差过大', status: '处理中', statusType: 'primary', date: '2026-06-01', handler: '运维工程师 张工' },
            { id: 'RPR20260528002', deviceName: '主路口·监控摄像头', fault: '画面模糊，无法正常对焦', status: '已派单', statusType: 'warning', date: '2026-05-28', handler: '运维工程师 李工' },
            { id: 'RPR20260520003', deviceName: '3号地块·智能灌溉阀', fault: '阀门无法正常关闭', status: '已完成', statusType: 'success', date: '2026-05-20', handler: '运维工程师 王工' },
            { id: 'RPR20260515004', deviceName: '果园入口·气象站', fault: '风速传感器无数据上报', status: '已完成', statusType: 'success', date: '2026-05-15', handler: '运维工程师 张工' }
        ]
    },

    showPicker() {
        this.setData({ showDevicePicker: true })
    },

    hidePicker() {
        this.setData({ showDevicePicker: false })
    },

    onDeviceSelect(e) {
        const index = e.currentTarget.dataset.index
        const device = this.data.devices[index]
        this.setData({
            selectedDevice: device.id,
            selectedDeviceName: device.name,
            showDevicePicker: false
        })
    },

    onFaultInput(e) {
        this.setData({ faultDesc: e.detail.value })
    },

    choosePhoto() {
        const count = this.data.maxPhotos - this.data.photos.length
        if (count <= 0) {
            wx.showToast({ title: '最多上传3张照片', icon: 'none' })
            return
        }
        wx.chooseImage({
            count: count,
            sizeType: ['compressed'],
            sourceType: ['album', 'camera'],
            success: (res) => {
                this.setData({
                    photos: this.data.photos.concat(res.tempFilePaths)
                })
            }
        })
    },

    removePhoto(e) {
        const index = e.currentTarget.dataset.index
        const photos = this.data.photos
        photos.splice(index, 1)
        this.setData({ photos })
    },

    submitRepair() {
        if (!this.data.selectedDevice) {
            wx.showToast({ title: '请选择报修设备', icon: 'none' })
            return
        }
        if (!this.data.faultDesc.trim()) {
            wx.showToast({ title: '请填写故障描述', icon: 'none' })
            return
        }
        wx.showModal({
            title: '确认提交',
            content: '确定提交报修工单吗？',
            success: (res) => {
                if (res.confirm) {
                    wx.showToast({ title: '报修工单已提交', icon: 'success' })
                    this.setData({
                        selectedDevice: '',
                        selectedDeviceName: '',
                        faultDesc: '',
                        photos: []
                    })
                }
            }
        })
    },

    preventBubble() {}
})
