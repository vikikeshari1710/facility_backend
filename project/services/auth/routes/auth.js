import express from 'express';
import jwt from 'jsonwebtoken';
import bcrypt from 'bcryptjs';
import { OAuth2Client } from 'googleapis';
import twilio from 'twilio';
import { v4 as uuidv4 } from 'uuid';
import supabase from '../../../config/database.js';
import logger from '../../../config/logger.js';
import { validateRequest } from '../../../middleware/validation.js';
import Joi from 'joi';

const router = express.Router();

// Initialize Google OAuth client
const googleClient = new OAuth2Client(
  process.env.GOOGLE_CLIENT_ID,
  process.env.GOOGLE_CLIENT_SECRET,
  process.env.GOOGLE_REDIRECT_URI
);

// Initialize Twilio client
const twilioClient = twilio(
  process.env.TWILIO_ACCOUNT_SID,
  process.env.TWILIO_AUTH_TOKEN
);

// Validation schemas
const otpRequestSchema = Joi.object({
  phone_e164: Joi.string().pattern(/^\+[1-9]\d{1,14}$/).required(),
  org_id: Joi.string().uuid().required()
});

const otpVerifySchema = Joi.object({
  phone_e164: Joi.string().pattern(/^\+[1-9]\d{1,14}$/).required(),
  otp: Joi.string().length(6).required(),
  org_id: Joi.string().uuid().required()
});

const generateJWT = (user) => {
  return jwt.sign(
    { 
      user_id: user.id, 
      org_id: user.org_id,
      email: user.email 
    },
    process.env.JWT_SECRET,
    { expiresIn: process.env.JWT_EXPIRES_IN || '24h' }
  );
};

// Google OAuth callback
router.post('/google/callback', async (req, res) => {
  try {
    const { token, org_id } = req.body;

    // Verify Google token
    const ticket = await googleClient.verifyIdToken({
      idToken: token,
      audience: process.env.GOOGLE_CLIENT_ID
    });

    const payload = ticket.getPayload();
    const { sub: googleSub, email, name, picture } = payload;

    // Check if user exists
    const { data: existingAuth } = await supabase
      .from('user_oauth_google')
      .select('user_id, users(*)')
      .eq('google_sub', googleSub)
      .single();

    let user;
    
    if (existingAuth) {
      user = existingAuth.users;
      
      // Update last login
      await supabase
        .from('user_oauth_google')
        .update({ last_login_at: new Date().toISOString() })
        .eq('user_id', user.id);
    } else {
      // Create new user
      const { data: newUser, error: userError } = await supabase
        .from('users')
        .insert({
          id: uuidv4(),
          org_id,
          full_name: name,
          email,
          picture_url: picture,
          status: 'active'
        })
        .select()
        .single();

      if (userError) {
        throw userError;
      }

      // Link Google OAuth
      await supabase
        .from('user_oauth_google')
        .insert({
          user_id: newUser.id,
          google_sub: googleSub,
          email,
          last_login_at: new Date().toISOString()
        });

      user = newUser;
    }

    const accessToken = generateJWT(user);

    res.json({
      access_token: accessToken,
      user: {
        id: user.id,
        full_name: user.full_name,
        email: user.email,
        picture_url: user.picture_url
      }
    });
  } catch (error) {
    logger.error('Google OAuth error:', error);
    res.status(400).json({ error: 'Invalid Google token' });
  }
});

// Request OTP
router.post('/otp/request', validateRequest(otpRequestSchema), async (req, res) => {
  try {
    const { phone_e164, org_id } = req.body;

    // Generate 6-digit OTP
    const otp = Math.floor(100000 + Math.random() * 900000).toString();
    const otpHash = await bcrypt.hash(otp, 10);

    // Store OTP in database
    await supabase
      .from('user_otp')
      .insert({
        id: uuidv4(),
        org_id,
        phone_e164,
        otp_hash: otpHash,
        expires_at: new Date(Date.now() + 10 * 60 * 1000).toISOString(), // 10 minutes
        attempts: 0
      });

    // Send SMS via Twilio
    await twilioClient.messages.create({
      body: `Your verification code is: ${otp}. Valid for 10 minutes.`,
      from: process.env.TWILIO_PHONE_NUMBER,
      to: phone_e164
    });

    logger.info(`OTP sent to ${phone_e164}`);
    res.json({ message: 'OTP sent successfully' });
  } catch (error) {
    logger.error('OTP request error:', error);
    res.status(500).json({ error: 'Failed to send OTP' });
  }
});

// Verify OTP
router.post('/otp/verify', validateRequest(otpVerifySchema), async (req, res) => {
  try {
    const { phone_e164, otp, org_id } = req.body;

    // Get latest OTP record
    const { data: otpRecord, error } = await supabase
      .from('user_otp')
      .select('*')
      .eq('phone_e164', phone_e164)
      .eq('org_id', org_id)
      .is('consumed_at', null)
      .gte('expires_at', new Date().toISOString())
      .order('created_at', { ascending: false })
      .limit(1)
      .single();

    if (error || !otpRecord) {
      return res.status(400).json({ error: 'Invalid or expired OTP' });
    }

    // Check attempts limit
    if (otpRecord.attempts >= 3) {
      return res.status(429).json({ error: 'Too many attempts. Request new OTP.' });
    }

    // Verify OTP
    const isValid = await bcrypt.compare(otp, otpRecord.otp_hash);
    
    if (!isValid) {
      // Increment attempts
      await supabase
        .from('user_otp')
        .update({ attempts: otpRecord.attempts + 1 })
        .eq('id', otpRecord.id);
        
      return res.status(400).json({ error: 'Invalid OTP' });
    }

    // Mark OTP as consumed
    await supabase
      .from('user_otp')
      .update({ consumed_at: new Date().toISOString() })
      .eq('id', otpRecord.id);

    // Check if user exists
    let { data: user } = await supabase
      .from('users')
      .select('*')
      .eq('org_id', org_id)
      .eq('phone_e164', phone_e164)
      .eq('status', 'active')
      .single();

    if (!user) {
      // Create new user
      const { data: newUser, error: userError } = await supabase
        .from('users')
        .insert({
          id: uuidv4(),
          org_id,
          full_name: `User ${phone_e164}`, // Placeholder name
          phone_e164,
          status: 'active'
        })
        .select()
        .single();

      if (userError) {
        throw userError;
      }

      user = newUser;
    }

    const accessToken = generateJWT(user);

    res.json({
      access_token: accessToken,
      user: {
        id: user.id,
        full_name: user.full_name,
        phone_e164: user.phone_e164
      }
    });
  } catch (error) {
    logger.error('OTP verification error:', error);
    res.status(500).json({ error: 'OTP verification failed' });
  }
});

// Refresh token
router.post('/refresh', async (req, res) => {
  try {
    const { refresh_token } = req.body;
    
    // In a production system, you'd verify the refresh token
    // and generate a new access token
    
    res.json({ message: 'Token refresh endpoint - implement as needed' });
  } catch (error) {
    logger.error('Token refresh error:', error);
    res.status(500).json({ error: 'Token refresh failed' });
  }
});

export default router;