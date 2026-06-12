// pages/buyer/product-detail/index.js — 商品详情页（拼多多风格完整版）
const api = require('../../../utils/api.js')

Page({
    data: {
        product: {},
        gradeClass: '',
        isFav: false,
        // 店铺信息
        shopInfo: {
            name: '赣州脐橙产地直供店',
            totalSold: '50',
            recentReviews: '128',
            recentSold: '8.6',
            approved: '500+'
        },
        shopGuarantees: ['店铺保障', '坏果包赔', '产地直发', '支持批量采购'],
        // 卖点文案
        sellingPoints: [
            { title: '正宗信丰产区', desc: '国家地理标志产品，果园直采，拒绝中间商加价' },
            { title: '糖度足口感好', desc: '糖度≥12°，果肉饱满多汁，酸甜适中不涩口' },
            { title: '分级筛选发货', desc: '优等果/中等果/次等果严格分级，大小均匀，坏果率低' },
            { title: '产地直发保障', desc: '现摘现发，新鲜直达，支持批量采购，按需供货' }
        ],
        // 评价数据
        reviewData: {
            total: '2,386',
            photoCount: 138,
            list: [
                {
                    avatar: '🍊',
                    name: '优等果采购商',
                    tag: '采购过2次',
                    content: '信丰脐橙一级果真的超棒！果型均匀，皮薄肉厚，汁水超多，糖度达标，客户反馈都很好，下次还会继续采购！'
                },
                {
                    avatar: '🌿',
                    name: '中等果采购商',
                    tag: '采购过5次',
                    content: '回购好几次了，中等果性价比很高，大小稳定，没有坏果，物流也快，适合做批发，推荐给同行们！'
                }
            ],
            photos: []
        },
        // 店铺评价标签
        shopTags: ['品质好', '价格实惠', '发货快', '果型均匀', '坏果率低', '服务周到', '支持批量', '新鲜度高']
    },

    onLoad(options) {
        if (options.id) {
            this.loadProduct(options.id)
        }
    },

    async loadProduct(id) {
        try {
            const res = await api.get('/products/' + id)
            const p = res || {}
            const gradeClassMap = { '优等': 'grade-premium', '中等': 'grade-medium', '次果': 'grade-low' }
            const origin = p.origin || '赣州'
            // 根据产地生成店铺名
            const shopName = '赣州' + origin + '脐橙产地直供店'
            // 晒单图使用同商品图片
            const photos = [api.getImageUrl(p.image), api.getImageUrl(p.image), api.getImageUrl(p.image), api.getImageUrl(p.image)]
            this.setData({
                product: {
                    id: p.id,
                    name: p.name,
                    price: p.price,
                    unit: p.unit || '斤',
                    quantity: p.quantity,
                    origin: origin,
                    grade: p.grade ? p.grade + '果' : '中等果',
                    type: p.type,
                    description: p.description,
                    seller_name: p.seller_name || '农户',
                    image: api.getImageUrl(p.image),
                    created_at: p.created_at || ''
                },
                gradeClass: gradeClassMap[p.grade] || 'grade-medium',
                'shopInfo.name': shopName,
                'reviewData.photos': photos
            })
        } catch (err) {
            console.error('加载商品详情失败', err)
            wx.showToast({ title: '加载失败', icon: 'none' })
        }
    },

    onPreviewImage() {
        if (this.data.product.image) {
            wx.previewImage({
                current: this.data.product.image,
                urls: [this.data.product.image]
            })
        }
    },

    onEnterShop() {
        wx.showToast({ title: '店铺页面开发中', icon: 'none' })
    },

    onFavorite() {
        this.setData({ isFav: !this.data.isFav })
        wx.showToast({ title: this.data.isFav ? '已收藏' : '取消收藏', icon: 'none' })
    },

    onContact() {
        wx.showToast({ title: '客服功能开发中', icon: 'none' })
    },

    onViewAllReviews() {
        wx.showToast({ title: '更多评价开发中', icon: 'none' })
    },

    onViewAllPhotos() {
        wx.showToast({ title: '更多晒图开发中', icon: 'none' })
    },

    onAddCart() {
        wx.showToast({ title: '已加入采购单', icon: 'success' })
    },

    onQuickOrder() {
        wx.showToast({ title: '下单成功', icon: 'success' })
    }
})
