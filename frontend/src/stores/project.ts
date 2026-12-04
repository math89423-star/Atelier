import { defineStore } from 'pinia'
import { ref, watch } from 'vue'
/** 项目域：顶栏项目切换 + 当前角色 */
export const useProjectStore = defineStore('project', () => {
  const projectId = ref(localStorage.getItem('suli.projectId') || '')
  const projects = ref<any[]>([])
  const selectedCharId = ref(localStorage.getItem('suli.selectedCharId') || '')
  watch(projectId, v => { try { localStorage.setItem('suli.projectId', v || '') } catch {} })
  watch(selectedCharId, v => { try { localStorage.setItem('suli.selectedCharId', v || '') } catch {} })
  // 多标签页共用同一个 suli.projectId；别的标签切项目后，本标签也要跟着换，不能只剩标题变。
  if (typeof window !== 'undefined') {
    window.addEventListener('storage', (event) => {
      if (event.key === 'suli.projectId' && event.newValue !== projectId.value) {
        projectId.value = event.newValue || ''
      }
      if (event.key === 'suli.selectedCharId' && event.newValue !== selectedCharId.value) {
        selectedCharId.value = event.newValue || ''
      }
    })
  }
  return { projectId, projects, selectedCharId }
})
