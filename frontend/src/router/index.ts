import { createRouter, createWebHistory } from "vue-router";
import { getStoredToken } from "@/utils/request";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "login",
      component: () => import("@/views/LoginView.vue"),
      meta: { public: true },
    },
    {
      path: "/",
      name: "smartband",
      component: () => import("@/views/SmartBandView.vue"),
    },
    {
      path: "/assessment",
      name: "assessment",
      component: () => import("@/views/AssessmentCenterView.vue"),
    },
    {
      path: "/healing",
      name: "healing",
      component: () => import("@/views/HealingCenterView.vue"),
    },
  ],
});

router.beforeEach((to) => {
  const hasToken = Boolean(getStoredToken());
  if (!to.meta.public && !hasToken) {
    return { name: "login" };
  }
  if (to.name === "login" && hasToken) {
    return { name: "smartband" };
  }
  return true;
});

export default router;
