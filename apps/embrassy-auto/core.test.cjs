const {test}=require("node:test");
const assert=require("node:assert/strict");
const {estimate}=require("./core.js");
const base={price:10000,deposit:2500,rate:10,months:36,running:460,subscription:600};
test("business plan scenario",()=>{const r=estimate(base);assert.equal(r.principal,7500);assert.equal(r.payment.toFixed(2),"242.00");assert.equal(r.monthlyTotal.toFixed(2),"702.00");assert.equal(r.interest.toFixed(2),"1212.14")});
test("zero interest and cash purchase",()=>{assert.equal(estimate({...base,rate:0,months:30}).payment,250);assert.equal(estimate({...base,deposit:10000}).payment,0)});
test("reject invalid values",()=>{for(const bad of [{deposit:10001},{rate:-1},{months:0},{months:1.5},{price:NaN},{running:-1},{subscription:Infinity}])assert.throws(()=>estimate({...base,...bad}),RangeError)});
