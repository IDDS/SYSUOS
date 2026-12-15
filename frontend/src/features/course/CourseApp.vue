<script setup lang="ts">
import {onBeforeUnmount,onMounted,shallowRef,watch} from 'vue'
import {api,bindAccount,type Account} from './api'
import ChatView from '../../views/chat/ChatView.vue'
import CourseWelcome from './CourseWelcome.vue'
const user=shallowRef<Account>()
watch(user,value=>bindAccount(value?.id),{flush:'sync'})
const registering=shallowRef(false)
const name=shallowRef('')
const password=shallowRef('')
const waiting=shallowRef(true)
const visible=shallowRef(false)
const caps=shallowRef(false)
function updateCaps(event:KeyboardEvent){caps.value=event.getModifierState('CapsLock')}
function clearPassword(){
  password.value=''
  visible.value=caps.value=false
}
function switchMode(){
  clearPassword()
  error.value=''
  registering.value=!registering.value
}
const error=shallowRef('')
function expired(){
  user.value=undefined
  clearPassword()
  error.value='登录已失效，请重新登录'
}
onMounted(async()=>{
  window.addEventListener('course:expired',expired)
  try { user.value=await api<Account>('me') }
  catch(e){if((e as Error).message!=='请登录课程账号') error.value='无法连接课程服务，请重启课程预览后再试。'}
  finally{waiting.value=false}
})
onBeforeUnmount(()=>window.removeEventListener('course:expired',expired))
async function enter(){
  if(waiting.value) return
  visible.value=false
  waiting.value=true
  error.value=''
  try{
    user.value=await api<Account>(registering.value?'register':'login',{name:name.value.trim(),password:password.value})
    name.value=''
    registering.value=false
  }catch(e){error.value=(e as Error).message}
  finally{clearPassword();waiting.value=false}
}
async function logout(){
  try{await api('logout',{});user.value=undefined}
  catch{window.alert('退出失败，请检查连接后重试')}
}
</script>
<template>
  <ChatView v-if="user" :key="user.id" :account="user" @logout="logout"/>
  <main v-else class="entry">
    <CourseWelcome/>
    <div class="form-area">
      <form @submit.prevent="enter">
        <h2>{{registering?'注册学生账号':'登录课程'}}</h2>
        <p class="hint">{{registering?'请用昵称注册，无需填写姓名和学号。':'学生和教师均使用独立课程账号登录。'}}</p>
        <label for="course-user">课程账号</label>
        <input id="course-user" v-model.trim="name" required minlength="3" maxlength="32"
          autocomplete="username" autocapitalize="none" spellcheck="false" :disabled="waiting"
          :placeholder="registering?'3 至 32 位，可用中文、字母、数字、下划线和短横线':'请输入课程账号'"/>
        <label for="course-password">密码</label>
        <div class="password">
          <input id="course-password" v-model="password" :type="visible?'text':'password'" required minlength="10" maxlength="128"
            :autocomplete="registering?'new-password':'current-password'" :disabled="waiting" autocapitalize="none" spellcheck="false" autocorrect="off"
            placeholder="至少 10 位" @keydown="updateCaps" @keyup="updateCaps" @blur="caps=false"/>
          <button type="button" :aria-label="visible?'隐藏密码':'显示密码'" :disabled="waiting" @click="visible=!visible">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2 12Q12-4 22 12Q12 28 2 12Z"/><circle cx="12" cy="12" r="3"/>
              <path v-if="visible" d="M3 3 21 21" />
            </svg>
          </button>
        </div>
        <p v-if="caps" class="caps" role="status">大写锁定已开启</p>
        <p role="alert" v-if="error">{{error}}</p>
        <button type="submit" :disabled="waiting">{{waiting?'连接中…':registering?'注册并进入课程':'登录'}}</button>
        <button type="button" class="switch" :disabled="waiting" @click="switchMode">{{registering?'已有账号，去登录':'首次使用？注册学生账号'}}</button>
        <p class="notice">课程按账号保存问题和回答，包括中断前的部分回答。任课老师可查阅学生问答。请勿输入个人信息或敏感资料。</p>
      </form>
    </div>
  </main>
</template>
<style scoped>
.entry{min-height:100dvh;display:grid;grid-template-columns:1fr 1fr;background:white}
.form-area{display:grid;place-items:center;padding:40px 8%}
form{width:min(100%,390px);border:0;margin:0;padding:0;box-shadow:none!important;background:transparent}
h2{font-size:32px;margin:0;line-height:1.4;color:#10274b}
.hint{font-size:15px;color:#617393;margin:8px 0 30px}
label{display:block;font-size:14px;font-weight:600;margin:20px 0 7px}
input{display:block;width:100%;min-width:0;font-size:16px;color:#172d50;border:1px solid #cdd9e9;border-radius:11px;padding:13px 14px;background:#fcfdff}
input::placeholder{color:#72829b;font-size:14px}
input:focus{outline:3px solid #e7f0ff;outline-offset:0;border-color:#4876e5}
.password{position:relative}
.password input{padding-right:48px}
.password button{position:absolute;right:4px;top:50%;transform:translateY(-50%);color:#566f94;padding:10px;display:flex}
.password svg{width:21px;height:21px}
button[type=submit]{display:block;width:100%;margin-top:28px;background:#245bd8;min-height:48px;font-size:16px;font-weight:600}
button[type=submit]:hover{background:#194dbe}
.switch{display:block;margin:10px auto;color:#2154be;font-size:14px}
.notice{margin-top:23px;padding-top:18px;border-top:1px solid #e2e9f4;font-size:13px;color:#64748e;line-height:1.8}
.caps,p[role=alert]{margin-top:7px;font-size:13px;color:#a82a35}
.caps{color:#915313}
@media(max-width:780px){
  .entry{grid-template-columns:minmax(0,1fr);grid-template-rows:auto 1fr}
  .form-area{align-items:start;padding:clamp(24px,5vh,44px) 7% 24px}
  h2{font-size:26px}
  .hint{margin:6px 0 22px;font-size:14px}
  .notice{margin-top:15px}
}
</style>
