/** @odoo-module **/

import { registry } from '@web/core/registry';
import { InternalTransferPage } from './internal_transfer';
import { InboundFlow } from './inbound_flow';
import { WholePalletOutboundPage } from './whole_outbound';
import { DisassemblyOutboundPage } from './disassembly_outbound';

class InboundPage extends InboundFlow {
    static template = 'wd_barcode_lite_core.InboundPage';
}

class WholeOutboundPage extends WholePalletOutboundPage {
    static template = 'wd_barcode_lite_core.WholePalletOutboundPage';
}

class BreakOutboundPage extends DisassemblyOutboundPage {
    static template = 'wd_barcode_lite_core.DisassemblyOutboundPage';
}

// Keep Core actions namespaced: stock_barcode_lite may be installed alongside this module.
registry.category('actions').add('wd_barcode_lite_core_inbound', InboundPage);
registry.category('actions').add('wd_barcode_lite_core_outbound_whole', WholeOutboundPage);
registry.category('actions').add('wd_barcode_lite_core_outbound_disassembly', BreakOutboundPage);
registry.category('actions').add('wd_barcode_lite_core_internal_transfer', InternalTransferPage);
