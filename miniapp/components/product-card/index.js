// components/product-card/index.js
Component({
    properties: {
        product: {
            type: Object,
            value: {}
        }
    },

    methods: {
        // 点击卡片跳转详情
        onTap() {
            const id = this.data.product.id
            if (id) {
                wx.navigateTo({
                    url: '/pages/buyer/index/index?productId=' + id
                })
            }
        },

        // 图片加载失败处理
        onImgError() {
            // 清除图片URL，显示占位符
            if (this.data.product.image) {
                this.setData({ 'product.image': '' })
            }
        }
    }
})
