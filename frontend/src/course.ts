import { createApp } from 'vue'
import 'element-plus/es/components/message/style/css'
import 'element-plus/es/components/message-box/style/css'
import './styles/variables.css'
import './features/course/style.css'
import './features/course/schedule.css'
import CourseApp from './features/course/CourseApp.vue'

createApp(CourseApp).mount('#app')
