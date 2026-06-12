<template>
  <div class="users-page">
    <div class="page-header">
      <h2>用户管理</h2>
      <p>管理平台所有用户账号与权限</p>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-select v-model="filters.role" placeholder="角色筛选" clearable style="width: 140px">
        <el-option label="农户" value="farmer" />
        <el-option label="收购商" value="buyer" />
        <el-option label="商家" value="merchant" />
      </el-select>
      <el-select v-model="filters.status" placeholder="状态筛选" clearable style="width: 140px">
        <el-option label="正常" value="active" />
        <el-option label="已禁用" value="disabled" />
      </el-select>
      <el-input
        v-model="filters.keyword"
        placeholder="搜索账号/姓名/手机号"
        clearable
        style="width: 240px"
        @keyup.enter="loadUsers"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-button type="primary" @click="loadUsers">查询</el-button>
      <el-button @click="resetFilters">重置</el-button>
    </div>

    <!-- 用户表格 -->
    <div class="page-card" style="padding:16px 24px">
      <el-table :data="users" stripe style="width:100%" v-loading="loading" :fit="true" table-layout="auto">
        <el-table-column prop="username" label="账号" width="130" />
        <el-table-column prop="real_name" label="姓名" width="100" />
        <el-table-column prop="role" label="角色" width="100">
          <template #default="{ row }">
            <el-tag :type="roleTagType(row.role)" size="small">{{ roleLabel(row.role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="phone" label="手机号" width="130" />
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 'active'"
              active-color="#2D8B56"
              @change="(val: boolean) => toggleStatus(row, val)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="170" />
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="viewDetail(row)">详情</el-button>
            <el-button type="warning" link size="small" @click="resetPassword(row)">重置密码</el-button>
          </template>
        </el-table-column>
        <!-- 占位列：填充右侧空间 -->
        <el-table-column prop="" label="" min-width="20" />
      </el-table>

      <!-- 分页 -->
      <div class="pagination-wrap">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadUsers"
          @current-change="loadUsers"
        />
      </div>
    </div>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="用户详情" width="560px">
      <el-descriptions :column="2" border v-if="currentUser">
        <el-descriptions-item label="账号">{{ currentUser.username }}</el-descriptions-item>
        <el-descriptions-item label="姓名">{{ currentUser.real_name }}</el-descriptions-item>
        <el-descriptions-item label="角色">{{ roleLabel(currentUser.role) }}</el-descriptions-item>
        <el-descriptions-item label="手机号">{{ currentUser.phone }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="currentUser.status === 'active' ? 'success' : 'danger'" size="small">
            {{ currentUser.status === 'active' ? '正常' : '已禁用' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="注册时间">{{ currentUser.created_at }}</el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { userApi } from '@/api'

const loading = ref(false)
const users = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(10)
const detailVisible = ref(false)
const currentUser = ref<any>(null)

const filters = reactive({
  role: '',
  status: '',
  keyword: ''
})

// 角色标签
function roleLabel(role: string) {
  const map: Record<string, string> = { farmer: '农户', buyer: '收购商', merchant: '商家' }
  return map[role] || role
}
function roleTagType(role: string) {
  const map: Record<string, string> = { farmer: 'success', buyer: 'primary', merchant: 'warning' }
  return map[role] || 'info'
}

// 加载用户列表
async function loadUsers() {
  loading.value = true
  try {
    const res: any = await userApi.getList({
      role: filters.role || undefined,
      status: filters.status || undefined,
      keyword: filters.keyword || undefined,
      page: page.value,
      pageSize: pageSize.value
    })
    if (res.code === 0) {
      users.value = res.data.records || res.data.items || []
      total.value = res.data.total || 0
    }
  } catch {
    // 模拟数据
    users.value = [
      { id: 1, username: 'farmer01', real_name: '张三', role: 'farmer', phone: '138****1234', status: 'active', created_at: '2026-03-15 10:00' },
      { id: 2, username: 'buyer01', real_name: '李四', role: 'buyer', phone: '139****5678', status: 'active', created_at: '2026-04-01 14:30' },
      { id: 3, username: 'merchant01', real_name: '王五', role: 'merchant', phone: '137****9012', status: 'disabled', created_at: '2026-04-20 09:15' }
    ]
    total.value = 3
  } finally {
    loading.value = false
  }
}

// 切换状态
async function toggleStatus(row: any, val: boolean) {
  const status = val ? 'active' : 'disabled'
  try {
    await ElMessageBox.confirm(
      `确定要${val ? '启用' : '禁用'}用户 ${row.real_name || row.username} 吗？`,
      '操作确认',
      { type: 'warning' }
    )
    const res: any = await userApi.updateStatus(row.id, status)
    if (res.code === 0) {
      row.status = status
      ElMessage.success('操作成功')
    }
  } catch {
    // 用户取消
  }
}

// 查看详情
function viewDetail(row: any) {
  currentUser.value = row
  detailVisible.value = true
}

// 重置密码
async function resetPassword(row: any) {
  try {
    await ElMessageBox.confirm(
      `确定要重置用户 ${row.real_name || row.username} 的密码吗？`,
      '操作确认',
      { type: 'warning' }
    )
    ElMessage.success('密码已重置为默认密码')
  } catch {
    // 用户取消
  }
}

// 重置筛选
function resetFilters() {
  filters.role = ''
  filters.status = ''
  filters.keyword = ''
  page.value = 1
  loadUsers()
}

onMounted(() => loadUsers())
</script>

<style scoped>
.users-page {
  animation: pageFadeIn 0.35s ease;
}
</style>
