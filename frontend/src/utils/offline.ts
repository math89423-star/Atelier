// 纯离线 APK 的构建标记：只影响入口与联网模块的显隐，不改变接口路径。
export const OFFLINE = import.meta.env.VITE_OFFLINE === '1'
