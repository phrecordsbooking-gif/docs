# Bank Transfer Setup Guide

## ⚠️ Fixed: Plaid API Error

The previous Plaid endpoint was incorrect. I've fixed it to use the correct Plaid Transfer API endpoints.

## Two Options for Bank Transfers

### Option 1: Stripe ACH (Recommended - Easier)

**Why Stripe ACH?**
- Simpler setup
- No separate Plaid account needed
- Works with your existing Stripe account
- Better documentation

**Setup Steps:**

1. **Configure Stripe** (if not already done):
   - Get Stripe Secret Key from: https://dashboard.stripe.com/apikeys
   - Enter in `SetupAPIs.py` when prompted

2. **Configure Bank Details**:
   - Run `SetupAPIs.py`
   - Choose option 1 (Stripe ACH)
   - Enter your bank details:
     - Routing Number
     - Account Number
     - Account Holder Name
     - Account Type (checking/savings)

3. **Verify Bank Account in Stripe**:
   - Go to Stripe Dashboard
   - Add bank account
   - Complete verification (micro-deposits)
   - Once verified, transfers will work

**How It Works:**
- Uses Stripe's ACH Direct Debit
- Transfers money from your Stripe balance to bank account
- Processing time: 2-7 business days
- Fees: Free (or minimal)

---

### Option 2: Plaid Transfer API (Advanced)

**Why Plaid?**
- Direct ACH transfers
- More control
- Real-time account verification

**Setup Steps:**

1. **Get Plaid Credentials**:
   - Sign up at: https://dashboard.plaid.com/
   - Get Client ID and Secret
   - Choose environment (Sandbox for testing)

2. **Connect Bank Account via Plaid Link**:
   - Plaid requires you to use Plaid Link (their UI component)
   - This gives you an `access_token` and `account_id`
   - You'll need to integrate Plaid Link in your app or use their API

3. **Configure in Setup Script**:
   - Run `SetupAPIs.py`
   - Choose option 2 (Plaid)
   - Enter:
     - Client ID
     - Secret
     - Access Token (from Plaid Link)
     - Account ID (from Plaid Link)
     - Origination Account ID (if you have one)

**How It Works:**
- Uses Plaid Transfer API
- Creates transfer intent first
- Then creates actual transfer
- Processing time: 1-3 business days
- Fees: Check Plaid pricing

---

## Quick Fix for Current Error

If you're getting the 404 error, here's what to do:

### Immediate Solution:

1. **Switch to Stripe ACH** (easiest):
   ```bash
   python SetupAPIs.py
   ```
   - Choose option 1 (Stripe)
   - Enter your bank details
   - Make sure Stripe is configured

2. **Or Fix Plaid Configuration**:
   - You need a Plaid `access_token` (from Plaid Link)
   - You need a Plaid `account_id` (from Plaid Link)
   - These can't be obtained without Plaid Link integration

### Why the Error Happened:

The endpoint `/processor/transfer/create` doesn't exist in Plaid's API. The correct endpoints are:
- `/transfer/intent/create` - Create transfer intent
- `/transfer/create` - Create actual transfer

But both require:
- Valid `access_token` (from Plaid Link)
- Valid `account_id` (from Plaid Link)

---

## Recommended Approach

**For most users: Use Stripe ACH**

1. It's simpler
2. Works with existing Stripe setup
3. Better documentation
4. Easier to test

**For advanced users: Use Plaid**

1. More control
2. Direct ACH
3. Real-time verification
4. But requires Plaid Link integration

---

## Testing

### Test Stripe ACH:
1. Use Stripe test mode
2. Add test bank account: `000123456789` (routing), `000123456789` (account)
3. Verify in Stripe Dashboard
4. Test transfer

### Test Plaid:
1. Use Sandbox environment
2. Use Plaid test credentials
3. Use test accounts from Plaid docs
4. Test transfer

---

## Need Help?

- **Stripe ACH**: https://stripe.com/docs/ach-direct-debit
- **Plaid Transfer**: https://plaid.com/docs/api/transfer/
- **Plaid Link**: https://plaid.com/docs/link/

---

## Updated Code

The code has been updated to:
- ✅ Use correct Plaid endpoints
- ✅ Support Stripe ACH as alternative
- ✅ Better error messages
- ✅ Clearer configuration options

Run `SetupAPIs.py` again to reconfigure!
