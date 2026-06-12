import fs from 'fs'
import path from 'path'
import net from 'net'
import { execSync } from 'child_process'

console.log("=== '橙智眸鉴' Web 管理端诊断工具 ===")
console.log("诊断时间:", new Date().toLocaleString())
console.log("---------------------------------------")

// 1. 检查 Node / npm 版本
console.log("1. 检查 Node.js 环境:")
console.log("   Node.js 版本:", process.version)
try {
    const npmVersion = execSync('npm -v').toString().trim()
    console.log("   npm 版本:    ", npmVersion)
} catch (e) {
    console.log("   npm 版本:     未检出 (请确认 npm 在环境变量中)")
}

// 2. 检查 node_modules 目录
console.log("\n2. 检查依赖文件夹 (node_modules):")
const nodeModulesPath = path.resolve('node_modules')
if (fs.existsSync(nodeModulesPath)) {
    console.log("   [OK] node_modules 目录存在")
} else {
    console.log("   [WARN] node_modules 目录不存在！请先运行 `npm install` 安装依赖。")
}

// 3. 检查 package.json
console.log("\n3. 检查 package.json 配置:")
try {
    const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'))
    console.log("   [OK] package.json 读取成功")
    if (pkg.scripts && pkg.scripts.dev) {
        console.log(`   [OK] dev 启动脚本配置为: "${pkg.scripts.dev}"`)
    } else {
        console.log("   [ERROR] package.json 中缺少 scripts.dev 配置！")
    }
} catch (e) {
    console.log("   [ERROR] package.json 读取失败:", e.message)
}

// 4. 检查 vite.config.ts
console.log("\n4. 检查 vite.config.ts 配置:")
try {
    const configPath = path.resolve('vite.config.ts')
    if (fs.existsSync(configPath)) {
        const content = fs.readFileSync(configPath, 'utf8')
        console.log("   [OK] vite.config.ts 文件存在")
        // Check port
        const portMatch = content.match(/port:\s*(\d+)/)
        const port = portMatch ? portMatch[1] : '3000'
        console.log(`   [INFO] vite.config.ts 配置的主端口为: ${port}`)
        
        const hostMatch = content.match(/host:\s*['"]([^'"]+)['"]/)
        const host = hostMatch ? hostMatch[1] : '未配置 (默认 localhost)'
        console.log(`   [INFO] host 绑定配置为: ${host}`)
    } else {
        console.log("   [ERROR] vite.config.ts 文件不存在！")
    }
} catch (e) {
    console.log("   [ERROR] vite.config.ts 读取失败:", e.message)
}

// Helper to check port status
function checkPort(port, host = '0.0.0.0') {
    return new Promise((resolve) => {
        const server = net.createServer()
        server.once('error', (err) => {
            if (err.code === 'EADDRINUSE') {
                resolve(true) // Port is occupied
            } else {
                resolve(false)
            }
        })
        server.once('listening', () => {
            server.close()
            resolve(false) // Port is free
        })
        server.listen(port, host)
    })
}

// 5. 检查端口占用
console.log("\n5. 检查端口占用状态:")
const portsToCheck = [3000, 5173, 5000]
const results = await Promise.all(portsToCheck.map(p => checkPort(p)))

portsToCheck.forEach((port, idx) => {
    const isOccupied = results[idx]
    if (isOccupied) {
        console.log(`   [BUSY] 端口 :${port} 已被占用`)
    } else {
        console.log(`   [FREE] 端口 :${port} 空闲`)
    }
})

// 6. 给出建议访问地址
console.log("\n6. 建议访问地址:")
const is3000Busy = results[0]
if (is3000Busy) {
    console.log("   [!] 3000 端口当前被占用，如果您已经启动了 `npm run dev`，请尝试访问：")
    console.log("       ➜  Local:   http://localhost:3000/")
    console.log("       ➜  127.0.0.1: http://127.0.0.1:3000/")
    console.log("       如果不是本服务占用的，Vite 会自动递增端口（例如 http://localhost:3001/）。")
} else {
    console.log("   [INFO] 开发服务尚未启动或 3000 端口已释放。请先运行 `npm run dev` 启动开发服务。")
}
console.log("   [INFO] 后端 API 服务代理建议连接: http://127.0.0.1:5000/")
console.log("================-----------------------")
