(function(){var e=[],t=[],n={adapters:e,queued:t,registerEditorAdapter(t){e.push(t)},addSummarization(...e){t.push([`addSummarization`,e])},addVision(...e){t.push([`addVision`,e])},addTagSuggestions(...e){t.push([`addTagSuggestions`,e])},init(){}},r=new Map,i=new WeakMap,a={};function o(e,t){r.set(e,t)}function s(e){a=e}function c(e=document){let t=[];e instanceof Element&&e.matches(`[data-baton-controller]`)&&t.push(e),t.push(...e.querySelectorAll(`[data-baton-controller]`));for(let e of t){let t=i.get(e)||new Set;i.set(e,t);for(let n of e.dataset.batonController.split(/\s+/).filter(Boolean)){if(t.has(n))continue;let i=r.get(n);if(i){t.add(n);try{i(e,a)}catch(e){console.error(`Baton: the ${n} controller failed`,e)}}}}}var l=new Map,u=new Map,d={register(e,t){return l.has(e)||l.set(e,new Set),l.get(e).add(t),u.has(e)&&t(u.get(e)),()=>l.get(e).delete(t)},unregister(e,t){l.get(e)?.delete(t)},emit(e,t,{sticky:n=!1}={}){n&&u.set(e,t);for(let n of l.get(e)||[])try{n(t)}catch(t){console.error(`Baton: an ${e} listener failed`,t)}}},f=(e,t=document)=>t.querySelector(e),p=(e,t=document)=>Array.from(t.querySelectorAll(e));function m(e,t=null){let n=document.getElementById(e);if(!n)return t;try{return JSON.parse(n.textContent)}catch{return t}}var h={"triangle-alert":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-triangle-alert"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3" />
  <path d="M12 9v4" />
  <path d="M12 17h.01" />
</svg>
`,check:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-check"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M20 6 9 17l-5-5" />
</svg>
`,"chevron-down":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-chevron-down"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m6 9 6 6 6-6" />
</svg>
`,"chevron-right":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-chevron-right"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m9 18 6-6-6-6" />
</svg>
`,"circle-alert":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-circle-alert"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <circle cx="12" cy="12" r="10" />
  <line x1="12" x2="12" y1="8" y2="12" />
  <line x1="12" x2="12.01" y1="16" y2="16" />
</svg>
`,"circle-check":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-circle-check"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <circle cx="12" cy="12" r="10" />
  <path d="m16 9-5.5 5.5L8 12" />
</svg>
`,info:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-info"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <circle cx="12" cy="12" r="10" />
  <path d="M12 16v-4" />
  <path d="M12 8h.01" />
</svg>
`,"loader-circle":`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-loader-circle"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M21 12a9 9 0 1 1-6.219-8.56" />
</svg>
`,monitor:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-monitor"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <rect width="20" height="14" x="2" y="3" rx="2" />
  <line x1="8" x2="16" y1="21" y2="21" />
  <line x1="12" x2="12" y1="17" y2="21" />
</svg>
`,moon:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-moon"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401" />
</svg>
`,search:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-search"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="m21 21-4.34-4.34" />
  <circle cx="11" cy="11" r="8" />
</svg>
`,sun:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-sun"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <circle cx="12" cy="12" r="4" />
  <path d="M12 2v2" />
  <path d="M12 20v2" />
  <path d="m4.93 4.93 1.41 1.41" />
  <path d="m17.66 17.66 1.41 1.41" />
  <path d="M2 12h2" />
  <path d="M20 12h2" />
  <path d="m6.34 17.66-1.41 1.41" />
  <path d="m19.07 4.93-1.41 1.41" />
</svg>
`,x:`<!-- @license lucide-static v1.82.0 - ISC -->
<svg
  class="lucide lucide-x"
  xmlns="http://www.w3.org/2000/svg"
  width="24"
  height="24"
  viewBox="0 0 24 24"
  fill="none"
  stroke="currentColor"
  stroke-width="2"
  stroke-linecap="round"
  stroke-linejoin="round"
>
  <path d="M18 6 6 18" />
  <path d="m6 6 12 12" />
</svg>
`},g=new Map;function _(e){return e.slice(e.indexOf(`>`,e.indexOf(`<svg`))+1,e.lastIndexOf(`</svg>`)).trim()}function v(e,t=``){return g.has(e)||g.set(e,h[e]?_(h[e]):``),`<svg class="${[`b-icon`,t].filter(Boolean).join(` `)}" viewBox="0 0 24 24" aria-hidden="true">${g.get(e)}</svg>`}var y=null;function b(){if(y)return y;try{y=JSON.parse(document.getElementById(`baton-i18n`)?.textContent||`{}`)}catch{y={}}return y}function x(e,t){let n=window.Baton?.translations,r=n&&typeof n[e]==`string`?n[e]:b()[e];return typeof r==`string`?(t&&(r=r.replace(/%\((\w+)\)s/g,(e,n)=>n in t?String(t[n]):e)),r):e}var S=String.raw`^(\/[a-z]{2}(?:-[a-z]+)?)?\/admin\/`;function C(e){return new RegExp(S+e).test(location.pathname)}function w(){let e=document.body.classList;return e.contains(`dashboard`)?`dashboard`:e.contains(`login`)||C(String.raw`login\/$`)?`login`:C(String.raw`logout\/$`)?`logout`:C(String.raw`password_change\/done\/$`)?`password_change_success`:C(String.raw`password_change\/$`)?`password_change`:C(String.raw`doc\/`)?`admindocs`:e.contains(`change-form`)||document.getElementById(`content-main`)?.querySelector(`form[id$="_form"]`)?/\/add\/$/.test(location.pathname)?`add_form`:`change_form`:e.contains(`change-list`)||document.getElementById(`changelist`)?`changelist`:e.contains(`delete-confirmation`)?`delete_confirmation`:document.getElementById(`change-history`)||/\/history\/$/.test(location.pathname)?`changehistory`:e.contains(`app-index`)?`app_index`:`default`}var T=`baton-theme`,E=[`light`,`dark`,`auto`],D=window.matchMedia(`(prefers-color-scheme: dark)`),O=null;function k(){try{let e=localStorage.getItem(T);return E.includes(e)?e:`auto`}catch{return`auto`}}function A(){return O||k()}function j(e=A()){return e===`auto`?D.matches?`dark`:`light`:e}function M(){let e=document.documentElement;e.dataset.theme=j(),e.dataset.themePreference=A(),document.dispatchEvent(new CustomEvent(`baton:theme`,{detail:{theme:e.dataset.theme}}))}function N(e){if(!O&&E.includes(e)){try{localStorage.setItem(T,e)}catch{}M()}}function P(e){O=E.includes(e.forceTheme)?e.forceTheme:null,D.addEventListener(`change`,()=>{A()===`auto`&&M()}),M()}var F={init:P,getPreference:A,setPreference:N,resolve:j};o(`language-switcher`,e=>{e.querySelector(`select`)?.addEventListener(`change`,()=>e.requestSubmit())});var I=Object.assign(window.Baton||{},{revision:`f7143ad52ceb2eaf798bdad91c5a20ea1ad8ecdf`,initialized:!1,config:{},Dispatcher:d,AI:n,theme:F,t:x,icon:v,controller:o,mount:c,dom:{$:f,$$:p},page(){return w()},init(e=m(`baton-config`,{})){if(this.initialized)return;this.initialized=!0,this.config=e;let t=this.detectPageHook?this.detectPageHook(w):w();this.currentPage=t,document.body.classList.add(`page-${t}`),F.init(e),s({config:e,page:t,t:x,Dispatcher:d}),c(document),document.addEventListener(`formset:added`,e=>c(e.target)),document.body.classList.add(`baton-ready`),d.emit(`onReady`,{page:t},{sticky:!0})}});window.Baton=I,document.readyState===`loading`?document.addEventListener(`DOMContentLoaded`,()=>I.init()):I.init()})();