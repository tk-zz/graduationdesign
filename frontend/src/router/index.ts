import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: (_to, _from, savedPosition) =>
    savedPosition ?? { top: 0, left: 0 },
  routes: [
    { path: '/', redirect: '/radar' },
    {
      path: '/radar',
      name: 'hot-radar',
      component: () => import('@/views/HotRadar.vue'),
      meta: {
        title: '热点雷达',
        subtitle: '跨平台事件聚合 · 按机会指数排序',
        nav: 'radar',
      },
    },
    {
      path: '/events/:id',
      name: 'event-detail',
      component: () => import('@/views/EventDetail.vue'),
      meta: {
        title: '事件详情',
        subtitle: '从热度、供给与生命周期判断机会',
        nav: 'event',
      },
    },
    {
      path: '/recommend',
      name: 'recommend',
      component: () => import('@/views/Recommend.vue'),
      meta: {
        title: '选题推荐',
        subtitle: '按当前账号画像重排 · 分数由后端计算',
        nav: 'recommend',
      },
    },
    {
      path: '/plans/:id',
      name: 'plan-detail',
      component: () => import('@/views/PlanDetail.vue'),
      meta: {
        title: '选题详情',
        subtitle: '证据约束下的可执行拍摄方案',
        nav: 'recommend',
      },
    },
    {
      path: '/evaluation',
      name: 'evaluation',
      component: () => import('@/views/Evaluation.vue'),
      meta: {
        title: '评估看板',
        subtitle: '回溯式离线评估 · 账号推荐 vs 纯热榜基线',
        nav: 'evaluation',
      },
    },
    {
      path: '/accounts',
      name: 'accounts',
      component: () => import('@/views/Accounts.vue'),
      meta: {
        title: '账号管理',
        subtitle: '画像、历史作品与派生标签',
        nav: 'accounts',
      },
    },
    {
      path: '/dashboard',
      name: 'dashboard',
      component: () => import('@/views/Dashboard.vue'),
      meta: {
        title: '数据看板',
        subtitle: '采集健康度、原始数据与事件排行',
        nav: 'dashboard',
      },
    },
    {
      path: '/:pathMatch(.*)*',
      name: 'not-found',
      component: () => import('@/views/NotFound.vue'),
      meta: {
        title: '页面未找到',
        subtitle: '返回热点雷达继续查看',
      },
    },
  ],
})

router.afterEach((to) => {
  const title = typeof to.meta.title === 'string' ? to.meta.title : '潮汐 TIDE'
  document.title = `${title} · 潮汐 TIDE`
})

export default router
