import express from 'express';
import { v4 as uuidv4 } from 'uuid';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';

const router = express.Router();

// Create invoice
router.post('/', authenticateToken, authorize('invoices', 'write'), async (req, res) => {
  try {
    const { customer_kind, customer_id, line_items, ...invoiceData } = req.body;
    
    // Generate invoice number
    const invoiceNo = `INV-${Date.now()}`;
    
    // Calculate totals
    let subtotal = 0;
    let totalTax = 0;
    
    const processedLineItems = line_items.map(item => {
      const lineTotal = item.qty * item.price;
      const lineTax = lineTotal * (item.tax_pct / 100);
      
      subtotal += lineTotal;
      totalTax += lineTax;
      
      return {
        id: uuidv4(),
        ...item
      };
    });

    const grandTotal = subtotal + totalTax;

    // Create invoice
    const invoice = {
      id: uuidv4(),
      org_id: req.org_id,
      customer_kind,
      customer_id,
      invoice_no: invoiceNo,
      date: new Date().toISOString().split('T')[0],
      due_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 30 days
      totals: {
        subtotal,
        tax: totalTax,
        grand: grandTotal
      },
      ...invoiceData
    };

    const { data: newInvoice, error: invoiceError } = await supabase
      .from('invoices')
      .insert(invoice)
      .select()
      .single();

    if (invoiceError) {
      throw invoiceError;
    }

    // Add line items
    const lineItemsWithInvoiceId = processedLineItems.map(item => ({
      ...item,
      invoice_id: newInvoice.id
    }));

    const { error: lineItemsError } = await supabase
      .from('invoice_lines')
      .insert(lineItemsWithInvoiceId);

    if (lineItemsError) {
      throw lineItemsError;
    }

    res.status(201).json({
      invoice: newInvoice,
      line_items: processedLineItems
    });
  } catch (error) {
    logger.error('Create invoice error:', error);
    res.status(500).json({ error: 'Failed to create invoice' });
  }
});

// List invoices
router.get('/', authenticateToken, authorize('invoices', 'read'), async (req, res) => {
  try {
    const { site_id, status, customer_kind, page = 1, limit = 20 } = req.query;
    
    let query = supabase
      .from('invoices')
      .select(`
        *,
        invoice_lines(*)
      `)
      .eq('org_id', req.org_id);

    if (site_id) {
      query = query.eq('site_id', site_id);
    }
    
    if (status) {
      query = query.eq('status', status);
    }
    
    if (customer_kind) {
      query = query.eq('customer_kind', customer_kind);
    }

    const { data: invoices, error } = await query
      .order('created_at', { ascending: false })
      .range((page - 1) * limit, page * limit - 1);

    if (error) {
      throw error;
    }

    res.json({ invoices });
  } catch (error) {
    logger.error('List invoices error:', error);
    res.status(500).json({ error: 'Failed to fetch invoices' });
  }
});

// Record payment
router.post('/:id/payments', authenticateToken, authorize('invoices', 'write'), async (req, res) => {
  try {
    const { method, ref_no, amount, metadata } = req.body;
    
    const payment = {
      id: uuidv4(),
      org_id: req.org_id,
      invoice_id: req.params.id,
      method,
      ref_no,
      amount,
      metadata,
      paid_at: new Date().toISOString()
    };

    const { data: newPayment, error } = await supabase
      .from('payments_ar')
      .insert(payment)
      .select()
      .single();

    if (error) {
      throw error;
    }

    // Update invoice status if fully paid
    const { data: invoice } = await supabase
      .from('invoices')
      .select('totals')
      .eq('id', req.params.id)
      .single();

    const { data: totalPayments } = await supabase
      .from('payments_ar')
      .select('amount')
      .eq('invoice_id', req.params.id);

    const paidAmount = totalPayments?.reduce((sum, p) => sum + p.amount, 0) || 0;
    const grandTotal = invoice?.totals?.grand || 0;

    if (paidAmount >= grandTotal) {
      await supabase
        .from('invoices')
        .update({ status: 'paid' })
        .eq('id', req.params.id);
    } else {
      await supabase
        .from('invoices')
        .update({ status: 'partial' })
        .eq('id', req.params.id);
    }

    res.status(201).json(newPayment);
  } catch (error) {
    logger.error('Record payment error:', error);
    res.status(500).json({ error: 'Failed to record payment' });
  }
});

export default router;