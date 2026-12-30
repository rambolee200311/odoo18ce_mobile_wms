/** @odoo-module **/

import { registry } from "@web/core/registry";
import { PdaRuntime } from "./runtime";
import "./components";
import "./actions";

registry.category("actions").add("pda_wms_builder_tv01.runtime", PdaRuntime);
