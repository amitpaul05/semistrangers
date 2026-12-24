// Runs without the page, so a notification arrives while the site is closed.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (event) => event.waitUntil(self.clients.claim()));

self.addEventListener("push", (event) => {
  const { title, body, friend } = event.data.json();
  event.waitUntil(
    self.registration.showNotification(title, {
      body,
      icon: "/icon-192.png",
      // A newer notification about the same friend replaces the older one.
      tag: `friend-${friend}`,
      renotify: true,
      data: { friend },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const { friend } = event.notification.data;
  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(([page]) =>
      page ? page.focus() : self.clients.openWindow(`/?friend=${friend}`),
    ),
  );
});
