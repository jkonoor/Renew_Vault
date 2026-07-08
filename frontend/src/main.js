import { createApp } from "vue";
import { Badge, frappeRequest, resourcesPlugin, setConfig } from "frappe-ui";
import App from "./App.vue";
import router from "./router";
import "./index.css";

setConfig("resourceFetcher", frappeRequest);

const app = createApp(App);
app.use(router);
app.use(resourcesPlugin);
app.component("Badge", Badge);
app.mount("#app");
