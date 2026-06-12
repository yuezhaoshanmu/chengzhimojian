// components/order-card/index.js
Component({
    properties: {
        order: {
            type: Object,
            value: {}
        }
    },

    methods: {
        // 操作按钮点击
        onAction(e) {
            const action = e.currentTarget.dataset.action
            this.triggerEvent('action', { action, order: this.data.order })
        },

        // 图片加载失败处理
        onImgError() {
            if (this.data.order.product_image) {
                this.setData({ 'order.product_image': '' })
            }
        }
    }
})
