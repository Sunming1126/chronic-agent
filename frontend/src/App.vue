<template>
  <div id="app">
    <router-view />
  </div>
</template>

<script setup lang="ts">
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #F9F7F4;
  overflow: hidden;
  color: #2D1B4E;
}

#app {
  width: 100%;
  height: 100vh;
  overflow: hidden;
}

/* ========== Global scrollbar ========== */
*::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

*::-webkit-scrollbar-track {
  background: transparent;
}

*::-webkit-scrollbar-thumb {
  background: rgba(45, 27, 78, 0.12);
  border-radius: 3px;
}

*::-webkit-scrollbar-thumb:hover {
  background: rgba(45, 27, 78, 0.25);
}

/* ========== Kill el-main native scrollbar globally ========== */
.el-main {
  overflow: hidden !important;
}

/* ========== Global UI polish ========== */

/* Card hover effect */
.el-card {
  transition: all 0.3s ease;
}

.el-card:hover {
  box-shadow: 0 4px 16px rgba(249, 115, 22, 0.08);
}

/* Smooth page transitions */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
