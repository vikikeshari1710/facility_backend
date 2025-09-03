import express from 'express';
import { v4 as uuidv4 } from 'uuid';
import { authenticateToken, authorize } from '../../../middleware/auth.js';
import { validateRequest } from '../../../middleware/validation.js';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';
import Joi from 'joi';

const router = express.Router();

const createBookingSchema = Joi.object({
  site_id: Joi.string().uuid().required(),
  guest_id: Joi.string().uuid(),
  guest_details: Joi.object({
    full_name: Joi.string().required(),
    email: Joi.string().email(),
    phone_e164: Joi.string(),
    kyc: Joi.object()
  }),
  check_in: Joi.date().required(),
  check_out: Joi.date().required(),
  adults: Joi.number().integer().min(1).default(1),
  children: Joi.number().integer().min(0).default(0),
  rooms: Joi.array().items(Joi.object({
    space_id: Joi.string().uuid().required(),
    rate_plan_id: Joi.string().uuid().required(),
    price_per_night: Joi.number().positive().required()
  })).min(1).required()
});

// Create booking
router.post('/', authenticateToken, authorize('bookings', 'write'), validateRequest(createBookingSchema), async (req, res) => {
  try {
    let { guest_id, guest_details, rooms, ...bookingData } = req.body;
    
    // Create guest if not provided
    if (!guest_id && guest_details) {
      const { data: newGuest, error: guestError } = await supabase
        .from('guests')
        .insert({
          id: uuidv4(),
          org_id: req.org_id,
          site_id: bookingData.site_id,
          ...guest_details
        })
        .select()
        .single();

      if (guestError) {
        throw guestError;
      }

      guest_id = newGuest.id;
    }

    // Create booking
    const booking = {
      id: uuidv4(),
      org_id: req.org_id,
      guest_id,
      ...bookingData,
      created_at: new Date().toISOString()
    };

    const { data: newBooking, error: bookingError } = await supabase
      .from('bookings')
      .insert(booking)
      .select()
      .single();

    if (bookingError) {
      throw bookingError;
    }

    // Add booking rooms
    const bookingRooms = rooms.map(room => ({
      id: uuidv4(),
      booking_id: newBooking.id,
      ...room
    }));

    const { error: roomsError } = await supabase
      .from('booking_rooms')
      .insert(bookingRooms);

    if (roomsError) {
      throw roomsError;
    }

    // Create folio
    const { data: folio } = await supabase
      .from('folios')
      .insert({
        id: uuidv4(),
        booking_id: newBooking.id,
        folio_no: `F${newBooking.id.substring(0, 8).toUpperCase()}`,
        created_at: new Date().toISOString()
      })
      .select()
      .single();

    res.status(201).json({
      booking: newBooking,
      rooms: bookingRooms,
      folio
    });
  } catch (error) {
    logger.error('Create booking error:', error);
    res.status(500).json({ error: 'Failed to create booking' });
  }
});

// List bookings
router.get('/', authenticateToken, authorize('bookings', 'read'), async (req, res) => {
  try {
    const { site_id, status, check_in, page = 1, limit = 20 } = req.query;
    
    let query = supabase
      .from('bookings')
      .select(`
        *,
        guests(full_name, email, phone_e164),
        booking_rooms(*, spaces(code, name))
      `)
      .eq('org_id', req.org_id);

    if (site_id) {
      query = query.eq('site_id', site_id);
    }
    
    if (status) {
      query = query.eq('status', status);
    }

    if (check_in) {
      query = query.gte('check_in', check_in);
    }

    const { data: bookings, error } = await query
      .order('created_at', { ascending: false })
      .range((page - 1) * limit, page * limit - 1);

    if (error) {
      throw error;
    }

    res.json({ bookings });
  } catch (error) {
    logger.error('List bookings error:', error);
    res.status(500).json({ error: 'Failed to fetch bookings' });
  }
});

// Check-in booking
router.patch('/:id/checkin', authenticateToken, authorize('bookings', 'write'), async (req, res) => {
  try {
    const { data: booking, error } = await supabase
      .from('bookings')
      .update({ status: 'in_house' })
      .eq('id', req.params.id)
      .eq('org_id', req.org_id)
      .select()
      .single();

    if (error) {
      throw error;
    }

    // Update room status
    await supabase
      .from('booking_rooms')
      .update({ status: 'occupied' })
      .eq('booking_id', req.params.id);

    res.json(booking);
  } catch (error) {
    logger.error('Check-in error:', error);
    res.status(500).json({ error: 'Failed to check-in booking' });
  }
});

export default router;