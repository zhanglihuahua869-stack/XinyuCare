import * as echarts from "echarts";
import type { ECharts, EChartsOption } from "echarts";
import { onBeforeUnmount, onMounted, type Ref } from "vue";

/**
 * ECharts 生命周期与自适应尺寸封装，避免重复初始化或路由切换后内存泄漏。
 */
export function useECharts(containerRef: Ref<HTMLElement | null>) {
  let chartInstance: ECharts | null = null;

  const handleResize = (): void => {
    chartInstance?.resize();
  };

  const initChart = (): ECharts | null => {
    if (!containerRef.value) return null;
    if (!chartInstance) {
      chartInstance = echarts.init(containerRef.value);
    }
    return chartInstance;
  };

  const setOption = (option: EChartsOption, notMerge = false): void => {
    const instance = initChart();
    instance?.setOption(option, notMerge);
  };

  onMounted(() => {
    initChart();
    window.addEventListener("resize", handleResize);
  });

  onBeforeUnmount(() => {
    window.removeEventListener("resize", handleResize);
    chartInstance?.dispose();
    chartInstance = null;
  });

  return { setOption, resize: handleResize };
}
