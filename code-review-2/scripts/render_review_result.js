#!/usr/bin/env node
/*
MIT License

Copyright (c) 2025 Colin McDonnell

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
*/
"use strict";
var __getOwnPropNames = Object.getOwnPropertyNames;
var __commonJS = (cb, mod) => function __require() {
  return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
};

// review_result_contract.cjs
var require_review_result_contract = __commonJS({
  "review_result_contract.cjs"(exports2, module2) {
    "use strict";
    var __defProp = Object.defineProperty;
    var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
    var __getOwnPropNames2 = Object.getOwnPropertyNames;
    var __hasOwnProp = Object.prototype.hasOwnProperty;
    var __export = (target, all) => {
      for (var name in all)
        __defProp(target, name, { get: all[name], enumerable: true });
    };
    var __copyProps = (to, from, except, desc) => {
      if (from && typeof from === "object" || typeof from === "function") {
        for (let key of __getOwnPropNames2(from))
          if (!__hasOwnProp.call(to, key) && key !== except)
            __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
      }
      return to;
    };
    var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);
    var review_result_contract_source_exports = {};
    __export(review_result_contract_source_exports, {
      ciAssessmentCapability: () => ciAssessmentCapability2,
      contractVersion: () => contractVersion,
      createToolArgs: () => createToolArgs,
      deadlineVerdictCapability: () => deadlineVerdictCapability2,
      deterministicVerdictCapability: () => deterministicVerdictCapability2,
      normalizeAndValidateResult: () => normalizeAndValidateResult2
    });
    module2.exports = __toCommonJS(review_result_contract_source_exports);
    var util_exports = {};
    __export(util_exports, {
      BIGINT_FORMAT_RANGES: () => BIGINT_FORMAT_RANGES,
      CONSTANT_CATCH: () => CONSTANT_CATCH,
      Class: () => Class,
      NUMBER_FORMAT_RANGES: () => NUMBER_FORMAT_RANGES,
      aborted: () => aborted,
      allowsEval: () => allowsEval,
      assert: () => assert,
      assertEqual: () => assertEqual,
      assertIs: () => assertIs,
      assertNever: () => assertNever,
      assertNotEqual: () => assertNotEqual,
      assignProp: () => assignProp,
      attachSchema: () => attachSchema,
      base64ToUint8Array: () => base64ToUint8Array,
      base64urlToUint8Array: () => base64urlToUint8Array,
      cached: () => cached,
      captureStackTrace: () => captureStackTrace,
      cleanEnum: () => cleanEnum,
      cleanRegex: () => cleanRegex,
      clone: () => clone,
      cloneDef: () => cloneDef,
      codePointLength: () => codePointLength,
      constantCatch: () => constantCatch,
      createTransparentProxy: () => createTransparentProxy,
      defineLazy: () => defineLazy,
      defineLazyInternal: () => defineLazyInternal,
      derived: () => derived,
      esc: () => esc,
      escapeRegex: () => escapeRegex,
      explicitlyAborted: () => explicitlyAborted,
      extend: () => extend,
      finalizeIssue: () => finalizeIssue,
      floatSafeRemainder: () => floatSafeRemainder,
      getElementAtPath: () => getElementAtPath,
      getEnumValues: () => getEnumValues,
      getLengthableOrigin: () => getLengthableOrigin,
      getParsedType: () => getParsedType,
      getSizableOrigin: () => getSizableOrigin,
      hexToUint8Array: () => hexToUint8Array,
      hide: () => hide,
      installLazyProp: () => installLazyProp,
      isObject: () => isObject,
      isPlainObject: () => isPlainObject,
      issue: () => issue,
      joinValues: () => joinValues,
      jsonStringifyReplacer: () => jsonStringifyReplacer,
      members: () => members,
      merge: () => merge,
      mergeDefs: () => mergeDefs,
      normalizeParams: () => normalizeParams,
      nullish: () => nullish,
      numKeys: () => numKeys,
      objectClone: () => objectClone,
      omit: () => omit,
      optionalKeys: () => optionalKeys,
      own: () => own,
      parsedType: () => parsedType,
      partial: () => partial,
      pick: () => pick,
      prefixIssues: () => prefixIssues,
      primitiveTypes: () => primitiveTypes,
      promiseAllObject: () => promiseAllObject,
      propertyKeyTypes: () => propertyKeyTypes,
      randomString: () => randomString,
      rawShape: () => rawShape,
      required: () => required,
      safeExtend: () => safeExtend,
      shallowClone: () => shallowClone,
      sizeCaps: () => sizeCaps,
      slugify: () => slugify,
      stringifyPrimitive: () => stringifyPrimitive,
      toZod: () => toZod,
      uint8ArrayToBase64: () => uint8ArrayToBase64,
      uint8ArrayToBase64url: () => uint8ArrayToBase64url,
      uint8ArrayToHex: () => uint8ArrayToHex,
      unwrapMessage: () => unwrapMessage
    });
    function assertEqual(val) {
      return val;
    }
    function assertNotEqual(val) {
      return val;
    }
    function toZod() {
      return (schema) => schema;
    }
    function assertIs(_arg) {
    }
    function assertNever(_x) {
      throw new Error("Unexpected value in exhaustive check");
    }
    function assert(_) {
    }
    function getEnumValues(entries) {
      const numericValues = Object.values(entries).filter((v) => typeof v === "number");
      const values = Object.entries(entries).filter(([k, _]) => numericValues.indexOf(+k) === -1).map(([_, v]) => v);
      return values;
    }
    function joinValues(array2, separator = "|") {
      return array2.map((val) => stringifyPrimitive(val)).join(separator);
    }
    function jsonStringifyReplacer(_, value) {
      if (typeof value === "bigint")
        return value.toString();
      return value;
    }
    var Cached = class {
      constructor(getter) {
        this._getter = getter;
        this._value = void 0;
      }
      get value() {
        const getter = this._getter;
        if (getter !== void 0) {
          this._value = getter();
          this._getter = void 0;
        }
        return this._value;
      }
    };
    function cached(getter) {
      return new Cached(getter);
    }
    function nullish(input2) {
      return input2 === null || input2 === void 0;
    }
    function cleanRegex(source) {
      const start = source.startsWith("^") ? 1 : 0;
      const end = source.endsWith("$") ? source.length - 1 : source.length;
      return source.slice(start, end);
    }
    function floatSafeRemainder(val, step) {
      const ratio = val / step;
      const roundedRatio = Math.round(ratio);
      const tolerance = 4 * Number.EPSILON * Math.max(Math.abs(ratio), 1);
      if (Math.abs(ratio - roundedRatio) < tolerance)
        return 0;
      return ratio - roundedRatio;
    }
    var EVALUATING = /* @__PURE__ */ Symbol("evaluating");
    function defineLazy(object2, key, getter) {
      let value = void 0;
      Object.defineProperty(object2, key, {
        get() {
          if (value === EVALUATING) {
            return void 0;
          }
          if (value === void 0) {
            value = EVALUATING;
            value = getter();
          }
          return value;
        },
        set(v) {
          Object.defineProperty(object2, key, {
            value: v
            // configurable: true,
          });
        },
        configurable: true
      });
    }
    function objectClone(obj) {
      return Object.create(Object.getPrototypeOf(obj), Object.getOwnPropertyDescriptors(obj));
    }
    function assignProp(target, prop, value) {
      Object.defineProperty(target, prop, {
        value,
        writable: true,
        enumerable: true,
        configurable: true
      });
    }
    function rawShape(def) {
      const desc = Object.getOwnPropertyDescriptor(def, "shape");
      return desc?.get ? desc.get.raw : desc?.value;
    }
    function sourceShape(schema) {
      return rawShape(schema._zod.def) ?? schema._zod.def.shape;
    }
    function deferProp(target, key, getter) {
      Object.defineProperty(target, key, {
        get() {
          const value = getter();
          assignProp(this, key, value);
          return value;
        },
        enumerable: true,
        configurable: true
      });
    }
    function putProp(target, key, value) {
      if (key in target)
        assignProp(target, key, value);
      else
        target[key] = value;
    }
    function mirrorShape(target, source, keys, wrap) {
      const raw = sourceShape(source);
      for (const key of keys) {
        const desc = Object.getOwnPropertyDescriptor(raw, key);
        if (!desc.enumerable)
          continue;
        if (desc.get) {
          deferProp(target, key, () => {
            const value = source._zod.def.shape[key];
            return wrap ? wrap(value, key) : value;
          });
        } else
          putProp(target, key, wrap ? wrap(desc.value, key) : desc.value);
      }
    }
    function mirrorProps(target, source) {
      for (const key of Reflect.ownKeys(source)) {
        const desc = Object.getOwnPropertyDescriptor(source, key);
        if (!desc.enumerable)
          continue;
        if (desc.get)
          deferProp(target, key, () => source[key]);
        else
          putProp(target, key, desc.value);
      }
    }
    function mergeDefs(...defs) {
      const mergedDescriptors = {};
      for (const def of defs) {
        const descriptors = Object.getOwnPropertyDescriptors(def);
        Object.assign(mergedDescriptors, descriptors);
      }
      return Object.defineProperties({}, mergedDescriptors);
    }
    function cloneDef(schema) {
      return mergeDefs(schema._zod.def);
    }
    function getElementAtPath(obj, path) {
      if (!path)
        return obj;
      return path.reduce((acc, key) => acc?.[key], obj);
    }
    function promiseAllObject(promisesObj) {
      const keys = Object.keys(promisesObj);
      const promises = keys.map((key) => promisesObj[key]);
      return Promise.all(promises).then((results) => {
        const resolvedObj = {};
        for (let i = 0; i < keys.length; i++) {
          resolvedObj[keys[i]] = results[i];
        }
        return resolvedObj;
      });
    }
    function randomString(length = 10) {
      const chars = "abcdefghijklmnopqrstuvwxyz";
      let str = "";
      for (let i = 0; i < length; i++) {
        str += chars[Math.floor(Math.random() * chars.length)];
      }
      return str;
    }
    function esc(str) {
      return JSON.stringify(str);
    }
    function slugify(input2) {
      return input2.toLowerCase().trim().replace(/[^\w\s-]/g, "").replace(/[\s_-]+/g, "-").replace(/^-+|-+$/g, "");
    }
    var captureStackTrace = "captureStackTrace" in Error ? Error.captureStackTrace : (..._args) => {
    };
    function isObject(data) {
      return typeof data === "object" && data !== null && !Array.isArray(data);
    }
    var allowsEval = /* @__PURE__ */ cached(() => {
      if (globalConfig.jitless) {
        return false;
      }
      if (typeof navigator !== "undefined" && navigator?.userAgent?.includes("Cloudflare")) {
        return false;
      }
      try {
        const F = Function;
        new F("");
        return true;
      } catch (_) {
        return false;
      }
    });
    function isPlainObject(o) {
      if (isObject(o) === false)
        return false;
      const ctor = o.constructor;
      if (ctor === void 0)
        return true;
      if (typeof ctor !== "function")
        return true;
      const prot = ctor.prototype;
      if (isObject(prot) === false)
        return false;
      if (Object.prototype.hasOwnProperty.call(prot, "isPrototypeOf") === false) {
        return false;
      }
      return true;
    }
    function shallowClone(o) {
      if (isPlainObject(o))
        return { ...o };
      if (Array.isArray(o))
        return [...o];
      if (o instanceof Map)
        return new Map(o);
      if (o instanceof Set)
        return new Set(o);
      return o;
    }
    function numKeys(data) {
      let keyCount = 0;
      for (const key in data) {
        if (Object.prototype.hasOwnProperty.call(data, key)) {
          keyCount++;
        }
      }
      return keyCount;
    }
    var getParsedType = (data) => {
      const t = typeof data;
      switch (t) {
        case "undefined":
          return "undefined";
        case "string":
          return "string";
        case "number":
          return Number.isNaN(data) ? "nan" : "number";
        case "boolean":
          return "boolean";
        case "function":
          return "function";
        case "bigint":
          return "bigint";
        case "symbol":
          return "symbol";
        case "object":
          if (Array.isArray(data)) {
            return "array";
          }
          if (data === null) {
            return "null";
          }
          if (data.then && typeof data.then === "function" && data.catch && typeof data.catch === "function") {
            return "promise";
          }
          if (typeof Map !== "undefined" && data instanceof Map) {
            return "map";
          }
          if (typeof Set !== "undefined" && data instanceof Set) {
            return "set";
          }
          if (typeof Date !== "undefined" && data instanceof Date) {
            return "date";
          }
          if (typeof File !== "undefined" && data instanceof File) {
            return "file";
          }
          return "object";
        default:
          throw new Error(`Unknown data type: ${t}`);
      }
    };
    var propertyKeyTypes = /* @__PURE__ */ new Set(["string", "number", "symbol"]);
    var primitiveTypes = /* @__PURE__ */ new Set([
      "string",
      "number",
      "bigint",
      "boolean",
      "symbol",
      "undefined"
    ]);
    function escapeRegex(str) {
      return str.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    }
    function clone(inst, def, params) {
      const cl = new inst._zod.constr(def ?? inst._zod.def);
      if (!def || params?.parent)
        cl._zod.parent = inst;
      return cl;
    }
    function normalizeParams(_params) {
      const params = _params;
      if (!params)
        return {};
      if (typeof params === "string")
        return { error: () => params };
      if (params?.message !== void 0) {
        if (params?.error !== void 0)
          throw new Error("Cannot specify both `message` and `error` params");
        params.error = params.message;
      }
      delete params.message;
      if (typeof params.error === "string")
        return { ...params, error: () => params.error };
      return params;
    }
    function createTransparentProxy(getter) {
      let target;
      return new Proxy({}, {
        get(_, prop, receiver) {
          target ?? (target = getter());
          return Reflect.get(target, prop, receiver);
        },
        set(_, prop, value, receiver) {
          target ?? (target = getter());
          return Reflect.set(target, prop, value, receiver);
        },
        has(_, prop) {
          target ?? (target = getter());
          return Reflect.has(target, prop);
        },
        deleteProperty(_, prop) {
          target ?? (target = getter());
          return Reflect.deleteProperty(target, prop);
        },
        ownKeys(_) {
          target ?? (target = getter());
          return Reflect.ownKeys(target);
        },
        getOwnPropertyDescriptor(_, prop) {
          target ?? (target = getter());
          return Reflect.getOwnPropertyDescriptor(target, prop);
        },
        defineProperty(_, prop, descriptor) {
          target ?? (target = getter());
          return Reflect.defineProperty(target, prop, descriptor);
        }
      });
    }
    function stringifyPrimitive(value) {
      if (typeof value === "bigint")
        return value.toString() + "n";
      if (typeof value === "string")
        return `"${value}"`;
      return `${value}`;
    }
    function optionalKeys(shape) {
      return Object.keys(shape).filter((k) => {
        return shape[k]._zod.optin !== void 0 && shape[k]._zod.optout === "optional";
      });
    }
    var NUMBER_FORMAT_RANGES = /* @__PURE__ */ (() => ({
      safeint: [Number.MIN_SAFE_INTEGER, Number.MAX_SAFE_INTEGER],
      int32: [-2147483648, 2147483647],
      uint32: [0, 4294967295],
      float32: [-34028234663852886e22, 34028234663852886e22],
      float64: [-Number.MAX_VALUE, Number.MAX_VALUE]
    }))();
    var BIGINT_FORMAT_RANGES = {
      int64: [/* @__PURE__ */ BigInt("-9223372036854775808"), /* @__PURE__ */ BigInt("9223372036854775807")],
      uint64: [/* @__PURE__ */ BigInt(0), /* @__PURE__ */ BigInt("18446744073709551615")]
    };
    function pick(schema, mask) {
      const currDef = schema._zod.def;
      const checks = currDef.checks;
      const hasChecks = checks && checks.length > 0;
      if (hasChecks) {
        throw new Error(".pick() cannot be used on object schemas containing refinements");
      }
      const newShape = {};
      mirrorShape(newShape, schema, maskedKeys(schema, mask));
      return clone(schema, mergeDefs(currDef, { shape: newShape, checks: [] }));
    }
    function maskedKeys(schema, mask) {
      const raw = sourceShape(schema);
      const keys = [];
      for (const key of Reflect.ownKeys(mask)) {
        if (!Object.getOwnPropertyDescriptor(raw, key)?.enumerable) {
          throw new Error(`Unrecognized key: "${String(key)}"`);
        }
        if (mask[key])
          keys.push(key);
      }
      return keys;
    }
    function omit(schema, mask) {
      const currDef = schema._zod.def;
      const checks = currDef.checks;
      const hasChecks = checks && checks.length > 0;
      if (hasChecks) {
        throw new Error(".omit() cannot be used on object schemas containing refinements");
      }
      const omitted = new Set(maskedKeys(schema, mask));
      const newShape = {};
      mirrorShape(newShape, schema, Reflect.ownKeys(sourceShape(schema)).filter((key) => !omitted.has(key)));
      return clone(schema, mergeDefs(currDef, { shape: newShape, checks: [] }));
    }
    function extend(schema, shape) {
      if (!isPlainObject(shape)) {
        throw new Error("Invalid input to extend: expected a plain object");
      }
      const checks = schema._zod.def.checks;
      const hasChecks = checks && checks.length > 0;
      if (hasChecks) {
        const existingShape = sourceShape(schema);
        for (const key of Reflect.ownKeys(shape)) {
          if (Object.getOwnPropertyDescriptor(existingShape, key) !== void 0) {
            throw new Error("Cannot overwrite keys on object schemas containing refinements. Use `.safeExtend()` instead.");
          }
        }
      }
      return clone(schema, mergeDefs(schema._zod.def, { shape: extended(schema, shape) }));
    }
    function extended(schema, shape) {
      const newShape = {};
      mirrorShape(newShape, schema, Reflect.ownKeys(sourceShape(schema)));
      mirrorProps(newShape, shape);
      return newShape;
    }
    function safeExtend(schema, shape) {
      if (!isPlainObject(shape)) {
        throw new Error("Invalid input to safeExtend: expected a plain object");
      }
      return clone(schema, mergeDefs(schema._zod.def, { shape: extended(schema, shape) }));
    }
    function merge(a, b) {
      if (!b?._zod?.def) {
        throw new Error("Invalid input to merge: expected an object schema. To merge a plain shape, use `.extend()`.");
      }
      if (a._zod.def.checks?.length) {
        throw new Error(".merge() cannot be used on object schemas containing refinements. Use .safeExtend() instead.");
      }
      const newShape = {};
      mirrorShape(newShape, a, Reflect.ownKeys(sourceShape(a)));
      mirrorShape(newShape, b, Reflect.ownKeys(sourceShape(b)));
      const def = mergeDefs(a._zod.def, {
        shape: newShape,
        get catchall() {
          return b._zod.def.catchall;
        },
        checks: b._zod.def.checks ?? []
      });
      return clone(a, def);
    }
    function partial(Class2, schema, mask, name = "partial") {
      const currDef = schema._zod.def;
      const checks = currDef.checks;
      const hasChecks = checks && checks.length > 0;
      if (hasChecks) {
        throw new Error(`.${name}() cannot be used on object schemas containing refinements`);
      }
      const selected = mask ? new Set(maskedKeys(schema, mask)) : void 0;
      const newShape = {};
      mirrorShape(newShape, schema, Reflect.ownKeys(sourceShape(schema)), Class2 && ((value, key) => selected && !selected.has(key) ? value : new Class2({ type: "optional", innerType: value })));
      return clone(schema, mergeDefs(schema._zod.def, { shape: newShape, checks: [] }));
    }
    function required(Class2, schema, mask) {
      const selected = mask ? new Set(maskedKeys(schema, mask)) : void 0;
      const newShape = {};
      mirrorShape(newShape, schema, Reflect.ownKeys(sourceShape(schema)), (value, key) => (
        // overwrite with non-optional
        selected && !selected.has(key) ? value : new Class2({ type: "nonoptional", innerType: value })
      ));
      return clone(schema, mergeDefs(schema._zod.def, { shape: newShape }));
    }
    function aborted(x, startIndex = 0) {
      if (x.aborted === true)
        return true;
      for (let i = startIndex; i < x.issues.length; i++) {
        if (x.issues[i]?.continue !== true) {
          return true;
        }
      }
      return false;
    }
    function explicitlyAborted(x, startIndex = 0) {
      if (x.aborted === true)
        return true;
      for (let i = startIndex; i < x.issues.length; i++) {
        if (x.issues[i]?.continue === false) {
          return true;
        }
      }
      return false;
    }
    function prefixIssues(path, issues) {
      return issues.map((iss) => {
        var _a3;
        (_a3 = iss).path ?? (_a3.path = []);
        iss.path.unshift(path);
        return iss;
      });
    }
    function unwrapMessage(message) {
      return typeof message === "string" ? message : message?.message;
    }
    function sizeCaps(defChecks) {
      const caps = [];
      for (const ch of defChecks ?? []) {
        const d = ch._zod.def;
        if (!/_(length|size)$|_equals$/.test(d.check))
          break;
        const max = d.maximum ?? d.length ?? d.size;
        if (max >= 0)
          caps.push([max, ch]);
      }
      return caps;
    }
    function attachSchema(issues, start, inst) {
      var _a3;
      for (let i = start; i < issues.length; i++) {
        (_a3 = issues[i]).schema ?? (_a3.schema = inst);
      }
    }
    function finalizeIssue(iss, ctx, config2) {
      var _a3;
      const traits = iss.inst?._zod?.traits;
      if (traits?.has("$ZodType")) {
        if (traits.has("$ZodCheck"))
          (_a3 = iss).schema ?? (_a3.schema = iss.inst);
        else
          iss.schema = iss.inst;
      }
      const schemaError = iss.schema !== iss.inst ? iss.schema?._zod.def?.error : void 0;
      const message = iss.message ? iss.message : unwrapMessage(iss.inst?._zod.def?.error?.(iss)) ?? unwrapMessage(schemaError?.(iss)) ?? unwrapMessage(ctx?.error?.(iss)) ?? unwrapMessage(config2.customError?.(iss)) ?? unwrapMessage(config2.localeError?.(iss)) ?? "Invalid input";
      const full = {};
      for (const k of Object.keys(iss)) {
        if (k === "inst" || k === "schema" || k === "continue" || k === "input" || k === "__proto__")
          continue;
        full[k] = iss[k];
      }
      full.path ?? (full.path = []);
      full.message = message;
      if (ctx?.reportInput) {
        full.input = iss.input;
      }
      return full;
    }
    function getSizableOrigin(input2) {
      if (input2 instanceof Set)
        return "set";
      if (input2 instanceof Map)
        return "map";
      if (input2 instanceof File)
        return "file";
      return "unknown";
    }
    var highSurrogate = /[\uD800-\uDBFF]/;
    function codePointLength(str) {
      const units = str.length;
      if (!highSurrogate.test(str))
        return units;
      let count = units;
      for (let i = 0; i < units - 1; i++) {
        if ((str.charCodeAt(i) & 64512) === 55296 && (str.charCodeAt(i + 1) & 64512) === 56320) {
          count--;
          i++;
        }
      }
      return count;
    }
    function getLengthableOrigin(input2) {
      if (Array.isArray(input2))
        return "array";
      if (typeof input2 === "string")
        return "string";
      return "unknown";
    }
    function parsedType(data) {
      const t = typeof data;
      switch (t) {
        case "number": {
          return Number.isNaN(data) ? "nan" : "number";
        }
        case "object": {
          if (data === null) {
            return "null";
          }
          if (Array.isArray(data)) {
            return "array";
          }
          const obj = data;
          if (obj && Object.getPrototypeOf(obj) !== Object.prototype && "constructor" in obj && obj.constructor) {
            return obj.constructor.name;
          }
        }
      }
      return t;
    }
    function issue(...args) {
      const [iss, input2, inst] = args;
      if (typeof iss === "string") {
        return {
          message: iss,
          code: "custom",
          input: input2,
          inst
        };
      }
      return { ...iss };
    }
    function cleanEnum(obj) {
      return Object.entries(obj).filter(([k, _]) => {
        return Number.isNaN(Number.parseInt(k, 10));
      }).map((el) => el[1]);
    }
    function base64ToUint8Array(base642) {
      const binaryString = atob(base642);
      const bytes = new Uint8Array(binaryString.length);
      for (let i = 0; i < binaryString.length; i++) {
        bytes[i] = binaryString.charCodeAt(i);
      }
      return bytes;
    }
    function uint8ArrayToBase64(bytes) {
      let binaryString = "";
      for (let i = 0; i < bytes.length; i++) {
        binaryString += String.fromCharCode(bytes[i]);
      }
      return btoa(binaryString);
    }
    function base64urlToUint8Array(base64url2) {
      const base642 = base64url2.replace(/-/g, "+").replace(/_/g, "/");
      const padding = "=".repeat((4 - base642.length % 4) % 4);
      return base64ToUint8Array(base642 + padding);
    }
    function uint8ArrayToBase64url(bytes) {
      return uint8ArrayToBase64(bytes).replace(/\+/g, "-").replace(/\//g, "_").replace(/=/g, "");
    }
    function hexToUint8Array(hex) {
      const cleanHex = hex.replace(/^0x/, "");
      if (cleanHex.length % 2 !== 0) {
        throw new Error("Invalid hex string length");
      }
      const bytes = new Uint8Array(cleanHex.length / 2);
      for (let i = 0; i < cleanHex.length; i += 2) {
        bytes[i / 2] = Number.parseInt(cleanHex.slice(i, i + 2), 16);
      }
      return bytes;
    }
    function uint8ArrayToHex(bytes) {
      return Array.from(bytes).map((b) => b.toString(16).padStart(2, "0")).join("");
    }
    var Class = class {
      constructor(..._args) {
      }
    };
    function members(proto, table) {
      for (const key in table) {
        const desc = Object.getOwnPropertyDescriptor(table, key);
        if (desc.get)
          Object.defineProperty(proto, key, { ...desc, enumerable: false });
        else
          defineBound(proto, key, desc.value);
      }
    }
    function own(inst, key, value, enumerable = true) {
      Object.defineProperty(inst, key, { configurable: true, writable: true, enumerable, value });
      return value;
    }
    function hide(inst, key, value) {
      return own(inst, key, value, false);
    }
    // @__NO_SIDE_EFFECTS__
    function derived(computes, table) {
      for (const key in computes) {
        const compute = computes[key];
        Object.defineProperty(table, key, {
          configurable: true,
          enumerable: true,
          get() {
            return own(this, key, compute(this));
          },
          set(value) {
            own(this, key, value);
          }
        });
      }
      return table;
    }
    function defineBound(proto, key, fn) {
      Object.defineProperty(proto, key, {
        configurable: true,
        get() {
          return this == null ? fn : own(this, key, fn.bind(this));
        },
        set(value) {
          own(this, key, value);
        }
      });
    }
    function claim(inst, sentinel) {
      const proto = Object.getPrototypeOf(inst);
      return sentinel in proto ? void 0 : proto;
    }
    var installing;
    var broke = false;
    var breaker = {
      configurable: true,
      get() {
        broke = true;
        return void 0;
      }
    };
    function defineLazyInternal(inst, key, compute) {
      const proto = Object.getPrototypeOf(inst._zod);
      if (key in proto && installing !== inst._zod) {
        installing = void 0;
        return;
      }
      installing = inst._zod;
      Object.defineProperty(proto, key, {
        configurable: true,
        get() {
          Object.defineProperty(this, key, breaker);
          const outer = broke;
          broke = false;
          try {
            const value = compute(this);
            if (broke)
              delete this[key];
            else
              Object.defineProperty(this, key, { configurable: true, writable: true, value });
            broke = broke || outer;
            return value;
          } catch (err) {
            delete this[key];
            broke = broke || outer;
            throw err;
          }
        },
        set(value) {
          Object.defineProperty(this, key, { configurable: true, writable: true, value });
        }
      });
    }
    function installLazyProp(inst, key, make, enumerable) {
      const proto = claim(inst, key);
      if (!proto)
        return;
      Object.defineProperty(proto, key, {
        configurable: true,
        get() {
          const desc = { configurable: true, writable: true, enumerable, value: void 0 };
          Object.defineProperty(this, key, desc);
          desc.value = make(this);
          Object.defineProperty(this, key, desc);
          return desc.value;
        },
        set(value) {
          Object.defineProperty(this, key, { configurable: true, writable: true, enumerable, value });
        }
      });
    }
    var CONSTANT_CATCH = "~constantCatch";
    function constantCatch(value) {
      const fn = () => value;
      fn[CONSTANT_CATCH] = true;
      return fn;
    }
    var _a;
    var _zodDesc = { value: void 0, enumerable: false };
    var _E = "captureStackTrace" in Error ? Error : null;
    function newError(Definition) {
      const E = _E;
      if (E) {
        const saved = E.stackTraceLimit;
        if (typeof saved === "number") {
          try {
            E.stackTraceLimit = 0;
          } catch {
            _E = null;
            return new Definition();
          }
          try {
            return new Definition();
          } finally {
            E.stackTraceLimit = saved;
          }
        }
      }
      return new Definition();
    }
    // @__NO_SIDE_EFFECTS__
    function $constructor(name, initializer3, proto, params) {
      const zodProto = {};
      function Internals(def) {
        this.def = def;
        this.constr = _;
        this.traits = /* @__PURE__ */ new Set();
      }
      Internals.prototype = zodProto;
      const protoMembers = proto;
      const initialized = protoMembers && /* @__PURE__ */ new WeakSet();
      function init(inst, def) {
        if (!inst._zod) {
          _zodDesc.value = new Internals(def);
          try {
            Object.defineProperty(inst, "_zod", _zodDesc);
          } finally {
            _zodDesc.value = void 0;
          }
        } else if (inst._zod.traits.has(name)) {
          return;
        }
        inst._zod.traits.add(name);
        initializer3(inst, def);
        if (initialized) {
          const own2 = Object.getPrototypeOf(inst);
          const ctorProto = inst._zod.constr.prototype;
          let up = own2;
          while (up && up !== ctorProto)
            up = Object.getPrototypeOf(up);
          const target = up ?? own2;
          if (!initialized.has(target)) {
            initialized.add(target);
            members(target, protoMembers);
          }
        }
        const proto2 = _.prototype;
        for (const k in proto2) {
          if (!Object.prototype.hasOwnProperty.call(proto2, k))
            continue;
          if (!(k in inst)) {
            inst[k] = proto2[k].bind(inst);
          }
        }
      }
      const Parent = params?.Parent ?? Object;
      class Definition extends Parent {
      }
      Object.defineProperty(Definition, "name", { value: name });
      function _(def) {
        const inst = params?.Parent ? newError(Definition) : this;
        init(inst, def);
        const deferred = inst._zod.deferred;
        if (deferred) {
          for (const fn of deferred) {
            fn();
          }
          inst._zod.deferred = void 0;
        }
        const pp = globalThis.__zod_globalConfig?.postProcessor;
        if (pp)
          pp(inst);
        return inst;
      }
      Object.defineProperty(_, "init", { value: init });
      Object.defineProperty(_, Symbol.hasInstance, {
        value: (inst) => {
          if (params?.Parent && inst instanceof params.Parent)
            return true;
          return inst?._zod?.traits?.has(name);
        }
      });
      Object.defineProperty(_, "name", { value: name });
      return _;
    }
    var $ZodAsyncError = class extends Error {
      constructor() {
        super(`Encountered Promise during synchronous parse. Use .parseAsync() instead.`);
      }
    };
    var $ZodEncodeError = class extends Error {
      constructor(name) {
        super(`Encountered unidirectional transform during encode: ${name}`);
        this.name = "ZodEncodeError";
      }
    };
    (_a = globalThis).__zod_globalConfig ?? (_a.__zod_globalConfig = {});
    var globalConfig = globalThis.__zod_globalConfig;
    function config(newConfig) {
      if (newConfig)
        Object.assign(globalConfig, newConfig);
      return globalConfig;
    }
    function _getMessage() {
      const internals = this._zod;
      internals.message ?? (internals.message = JSON.stringify(internals.def, jsonStringifyReplacer, 2));
      return internals.message;
    }
    function _setMessage(value) {
      this._zod.message = value;
    }
    var _messageDesc = {
      get: _getMessage,
      set: _setMessage,
      enumerable: true,
      configurable: true
    };
    var _issuesDesc = { value: void 0, enumerable: false };
    var _installedToString = /* @__PURE__ */ new WeakSet([Object.prototype, Error.prototype]);
    var initializer = (inst, def) => {
      inst.name = "$ZodError";
      _issuesDesc.value = def;
      Object.defineProperty(inst, "issues", _issuesDesc);
      _issuesDesc.value = void 0;
      Object.defineProperty(inst, "message", _messageDesc);
      const proto = Object.getPrototypeOf(inst);
      if (!_installedToString.has(proto)) {
        _installedToString.add(proto);
        Object.defineProperty(proto, "toString", {
          configurable: true,
          enumerable: false,
          get() {
            const value = () => this.message;
            Object.defineProperty(this, "toString", { value, configurable: true, writable: true });
            return value;
          },
          set(value) {
            Object.defineProperty(this, "toString", { value, configurable: true, writable: true });
          }
        });
      }
    };
    var $ZodError = /* @__PURE__ */ $constructor("$ZodError", initializer);
    function node(obj, key, make) {
      if (!Object.prototype.hasOwnProperty.call(obj, key)) {
        if (key === "__proto__") {
          Object.defineProperty(obj, key, { value: make(), writable: true, enumerable: true, configurable: true });
        } else {
          obj[key] = make();
        }
      }
      return obj[key];
    }
    function flattenError(error2, mapper = (issue2) => issue2.message) {
      const fieldErrors = {};
      const formErrors = [];
      for (const sub of error2.issues) {
        if (sub.path.length > 0) {
          node(fieldErrors, sub.path[0], () => []).push(mapper(sub));
        } else {
          formErrors.push(mapper(sub));
        }
      }
      return { formErrors, fieldErrors };
    }
    function formatError(error2, mapper = (issue2) => issue2.message) {
      const fieldErrors = { _errors: [] };
      const processError = (error3, path = []) => {
        for (const issue2 of error3.issues) {
          if (issue2.code === "invalid_union" && issue2.errors.length) {
            issue2.errors.map((issues) => processError({ issues }, [...path, ...issue2.path]));
          } else if (issue2.code === "invalid_key") {
            processError({ issues: issue2.issues }, [...path, ...issue2.path]);
          } else if (issue2.code === "invalid_element") {
            processError({ issues: issue2.issues }, [...path, ...issue2.path]);
          } else {
            const fullpath = [...path, ...issue2.path];
            if (fullpath.length === 0) {
              fieldErrors._errors.push(mapper(issue2));
            } else {
              let curr = fieldErrors;
              let i = 0;
              while (i < fullpath.length) {
                const el = fullpath[i];
                const terminal = i === fullpath.length - 1;
                if (el === "_errors") {
                  if (terminal)
                    curr._errors.push(mapper(issue2));
                  i++;
                  continue;
                }
                if (!Object.prototype.hasOwnProperty.call(curr, el)) {
                  Object.defineProperty(curr, el, {
                    value: { _errors: [] },
                    enumerable: true,
                    writable: true,
                    configurable: true
                  });
                }
                const node2 = curr[el];
                if (terminal) {
                  node2._errors.push(mapper(issue2));
                }
                curr = node2;
                i++;
              }
            }
          }
        }
      };
      processError(error2);
      return fieldErrors;
    }
    function finalizeParams(callee, params) {
      return { callee: params?.callee ?? callee, Err: params?.Err };
    }
    var _parse = (_Err) => {
      const fn = (schema, value, _ctx, _params) => {
        const ctx = _ctx ? { ..._ctx, async: false } : { async: false };
        const result2 = schema._zod.run({ value, issues: [] }, ctx);
        if (result2 instanceof Promise) {
          throw new $ZodAsyncError();
        }
        if (result2.issues.length) {
          const e = new (_params?.Err ?? _Err)(result2.issues.map((iss) => finalizeIssue(iss, ctx, config())));
          captureStackTrace(e, _params?.callee ?? fn);
          throw e;
        }
        return result2.value;
      };
      return fn;
    };
    var _parseAsync = (_Err) => {
      const fn = async (schema, value, _ctx, params) => {
        const ctx = _ctx ? { ..._ctx, async: true } : { async: true };
        let result2 = schema._zod.run({ value, issues: [] }, ctx);
        if (result2 instanceof Promise)
          result2 = await result2;
        if (result2.issues.length) {
          const e = new (params?.Err ?? _Err)(result2.issues.map((iss) => finalizeIssue(iss, ctx, config())));
          captureStackTrace(e, params?.callee ?? fn);
          throw e;
        }
        return result2.value;
      };
      return fn;
    };
    var _safeParse = (_Err) => (schema, value, _ctx) => {
      const ctx = _ctx ? { ..._ctx, async: false } : { async: false };
      const result2 = schema._zod.run({ value, issues: [] }, ctx);
      if (result2 instanceof Promise) {
        throw new $ZodAsyncError();
      }
      return result2.issues.length ? failure(_Err, result2.issues, ctx) : { success: true, data: result2.value };
    };
    function failure(Err, issues, ctx) {
      let error2;
      return {
        success: false,
        get error() {
          if (!error2) {
            error2 = new Err(issues.map((iss) => finalizeIssue(iss, ctx, config())));
            issues = void 0;
            ctx = void 0;
          }
          return error2;
        },
        set error(e) {
          error2 = e;
          issues = void 0;
          ctx = void 0;
        }
      };
    }
    var _safeParseAsync = (_Err) => async (schema, value, _ctx) => {
      const ctx = _ctx ? { ..._ctx, async: true } : { async: true };
      let result2 = schema._zod.run({ value, issues: [] }, ctx);
      if (result2 instanceof Promise)
        result2 = await result2;
      return result2.issues.length ? failure(_Err, result2.issues, ctx) : { success: true, data: result2.value };
    };
    var COMPILE_INVALID = /* @__PURE__ */ Symbol.for("zod.compile.invalid");
    var COMPILE_FALLBACK = /* @__PURE__ */ Symbol.for("zod.compile.fallback");
    var validate = ((schema, value, _ctx) => {
      const validator = schema._zod.bag.validator;
      if (validator !== void 0) {
        if (validator(value) !== COMPILE_INVALID)
          return true;
        if (validator.definite === true && _ctx === void 0)
          return false;
      }
      return validateFallback(schema, value, _ctx);
    });
    function validateFallback(schema, value, _ctx) {
      const ctx = _ctx ? { ..._ctx, async: false, abortEarly: true } : { async: false, abortEarly: true };
      const fallbackRun = schema._zod.bag.fallbackRun;
      let result2;
      if (fallbackRun) {
        ctx[COMPILE_FALLBACK] = true;
        result2 = fallbackRun({ value, issues: [] }, ctx);
      } else {
        result2 = schema._zod.run({ value, issues: [] }, ctx);
      }
      if (result2 instanceof Promise) {
        throw new $ZodAsyncError();
      }
      return result2.issues.length === 0;
    }
    var validateAsync = async (schema, value, _ctx) => {
      const ctx = _ctx ? { ..._ctx, async: true, abortEarly: true } : { async: true, abortEarly: true };
      let result2 = schema._zod.run({ value, issues: [] }, ctx);
      if (result2 instanceof Promise)
        result2 = await result2;
      return result2.issues.length === 0;
    };
    var _encode = (_Err) => {
      const parse2 = _parse(_Err);
      const fn = (schema, value, _ctx, _params) => {
        const ctx = _ctx ? { ..._ctx, direction: "backward" } : { direction: "backward" };
        return parse2(schema, value, ctx, finalizeParams(fn, _params));
      };
      return fn;
    };
    var _decode = (_Err) => {
      const parse2 = _parse(_Err);
      const fn = (schema, value, _ctx, _params) => {
        return parse2(schema, value, _ctx, finalizeParams(fn, _params));
      };
      return fn;
    };
    var _encodeAsync = (_Err) => {
      const parseAsync2 = _parseAsync(_Err);
      const fn = async (schema, value, _ctx, _params) => {
        const ctx = _ctx ? { ..._ctx, direction: "backward" } : { direction: "backward" };
        return await parseAsync2(schema, value, ctx, finalizeParams(fn, _params));
      };
      return fn;
    };
    var _decodeAsync = (_Err) => {
      const parseAsync2 = _parseAsync(_Err);
      const fn = async (schema, value, _ctx, _params) => {
        return await parseAsync2(schema, value, _ctx, finalizeParams(fn, _params));
      };
      return fn;
    };
    var _safeEncode = (_Err) => (schema, value, _ctx) => {
      const ctx = _ctx ? { ..._ctx, direction: "backward" } : { direction: "backward" };
      return _safeParse(_Err)(schema, value, ctx);
    };
    var _safeDecode = (_Err) => (schema, value, _ctx) => {
      return _safeParse(_Err)(schema, value, _ctx);
    };
    var _safeEncodeAsync = (_Err) => async (schema, value, _ctx) => {
      const ctx = _ctx ? { ..._ctx, direction: "backward" } : { direction: "backward" };
      return _safeParseAsync(_Err)(schema, value, ctx);
    };
    var _safeDecodeAsync = (_Err) => async (schema, value, _ctx) => {
      return _safeParseAsync(_Err)(schema, value, _ctx);
    };
    var cuid = /^[cC][0-9a-z]{6,}$/;
    var cuid2 = /^[0-9a-z]+$/;
    var ulid = /^[0-7][0-9A-HJKMNP-TV-Za-hjkmnp-tv-z]{25}$/;
    var xid = /^[0-9a-vA-V]{20}$/;
    var ksuid = /^[A-Za-z0-9]{27}$/;
    var nanoid = /^[a-zA-Z0-9_-]{21}$/;
    function nanoidOfLength(length) {
      return new RegExp(`^[a-zA-Z0-9_-]{${length}}$`);
    }
    var duration = /^P(?:(\d+W)|(?!.*W)(?=\d|T\d)(\d+Y)?(\d+M)?(\d+D)?(T(?=\d)(\d+H)?(\d+M)?(\d+([.,]\d+)?S)?)?)$/;
    var guid = /^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$/;
    var uuid = (version2) => {
      if (!version2)
        return /^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}|00000000-0000-0000-0000-000000000000|ffffffff-ffff-ffff-ffff-ffffffffffff)$/;
      return new RegExp(`^([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-${version2}[0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12})$`);
    };
    var email = /^(?:[A-Za-z0-9_'+\-]+\.)*[A-Za-z0-9_'+\-]*[A-Za-z0-9_+-]@(?:[A-Za-z0-9][A-Za-z0-9\-]*\.)+[A-Za-z]{2,}$/;
    var _emoji = `^(?=[\\s\\S]*[\\p{Extended_Pictographic}\\p{Regional_Indicator}\\u20E3])[\\p{Extended_Pictographic}\\p{Emoji_Component}]+$`;
    function emoji() {
      return new RegExp(_emoji, "u");
    }
    var ipv4 = /^(?:(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]|[0-9])\.){3}(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]|[0-9])$/;
    var ipv6 = /^(([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|:((:[0-9a-fA-F]{1,4}){1,7}|:))$/;
    var cidrv4 = /^((25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]|[0-9])\.){3}(25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9][0-9]|[0-9])\/([0-9]|[1-2][0-9]|3[0-2])$/;
    var cidrv6 = /^(([0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,7}:|([0-9a-fA-F]{1,4}:){1,6}:[0-9a-fA-F]{1,4}|([0-9a-fA-F]{1,4}:){1,5}(:[0-9a-fA-F]{1,4}){1,2}|([0-9a-fA-F]{1,4}:){1,4}(:[0-9a-fA-F]{1,4}){1,3}|([0-9a-fA-F]{1,4}:){1,3}(:[0-9a-fA-F]{1,4}){1,4}|([0-9a-fA-F]{1,4}:){1,2}(:[0-9a-fA-F]{1,4}){1,5}|[0-9a-fA-F]{1,4}:((:[0-9a-fA-F]{1,4}){1,6})|:((:[0-9a-fA-F]{1,4}){1,7}|:))\/(12[0-8]|1[01][0-9]|[1-9]?[0-9])$/;
    var base64 = /^$|^(?:[0-9a-zA-Z+/]{4})*(?:(?:[0-9a-zA-Z+/]{2}==)|(?:[0-9a-zA-Z+/]{3}=))?$/;
    var base64url = /^(?:[A-Za-z0-9_-]{4})*(?:[A-Za-z0-9_-]{2,3})?$/;
    var httpProtocol = /^https?$/;
    var e164 = /^\+[1-9]\d{6,14}$/;
    var dateSource = `(?:(?:\\d\\d[2468][048]|\\d\\d[13579][26]|\\d\\d0[48]|[02468][048]00|[13579][26]00)-02-29|\\d{4}-(?:(?:0[13578]|1[02])-(?:0[1-9]|[12]\\d|3[01])|(?:0[469]|11)-(?:0[1-9]|[12]\\d|30)|(?:02)-(?:0[1-9]|1\\d|2[0-8])))`;
    function anchor(source) {
      return new RegExp(`^${source}$`);
    }
    var date = /* @__PURE__ */ anchor(dateSource);
    function timeSource(args) {
      const hhmm = `(?:[01]\\d|2[0-3]):[0-5]\\d`;
      const regex = typeof args.precision === "number" ? args.precision === -1 ? `${hhmm}` : args.precision === 0 ? `${hhmm}:[0-5]\\d` : `${hhmm}:[0-5]\\d\\.\\d{${args.precision}}` : args.seconds ? `${hhmm}:[0-5]\\d(?:\\.\\d+)?` : `${hhmm}(?::[0-5]\\d(?:\\.\\d+)?)?`;
      return regex;
    }
    function time(args) {
      return new RegExp(`^${timeSource(args)}$`);
    }
    function datetime(args) {
      const opts = ["Z"];
      if (args.offset)
        opts.push(`([+-](?:[01]\\d|2[0-3]):[0-5]\\d)`);
      const qualified = `${timeSource({ precision: args.precision, seconds: true })}(?:${opts.join("|")})`;
      const timeRegex = args.local ? `${qualified}|${timeSource({ precision: args.precision })}` : qualified;
      return new RegExp(`^${dateSource}T(?:${timeRegex})$`);
    }
    var anyString = /^[\s\S]{0,}$/;
    var number = /^-?\d+(?:\.\d+)?$/;
    var boolean = /^(?:true|false)$/i;
    var lowercase = /^[^A-Z]*$/;
    var uppercase = /^[^a-z]*$/;
    var $ZodCheck = /* @__PURE__ */ $constructor("$ZodCheck", (inst, def) => {
      var _a3;
      inst._zod ?? (inst._zod = {});
      inst._zod.def = def;
      (_a3 = inst._zod).onattach ?? (_a3.onattach = []);
    });
    var _whenHasLength = (payload) => {
      const val = payload.value;
      return !nullish(val) && val.length !== void 0;
    };
    var numericOriginMap = {
      number: "number",
      bigint: "bigint",
      object: "date"
    };
    var $ZodCheckLessThan = /* @__PURE__ */ $constructor("$ZodCheckLessThan", (inst, def) => {
      $ZodCheck.init(inst, def);
      const origin = numericOriginMap[typeof def.value];
      inst._zod.check = (payload) => {
        if (def.inclusive ? payload.value <= def.value : payload.value < def.value) {
          return;
        }
        payload.issues.push({
          origin: numericOriginMap[typeof payload.value] ?? origin,
          code: "too_big",
          maximum: typeof def.value === "object" ? def.value.getTime() : def.value,
          input: payload.value,
          inclusive: def.inclusive,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckGreaterThan = /* @__PURE__ */ $constructor("$ZodCheckGreaterThan", (inst, def) => {
      $ZodCheck.init(inst, def);
      const origin = numericOriginMap[typeof def.value];
      inst._zod.check = (payload) => {
        if (def.inclusive ? payload.value >= def.value : payload.value > def.value) {
          return;
        }
        payload.issues.push({
          origin: numericOriginMap[typeof payload.value] ?? origin,
          code: "too_small",
          minimum: typeof def.value === "object" ? def.value.getTime() : def.value,
          input: payload.value,
          inclusive: def.inclusive,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckMultipleOf = /* @__PURE__ */ $constructor("$ZodCheckMultipleOf", (inst, def) => {
      $ZodCheck.init(inst, def);
      inst._zod.check = (payload) => {
        if (typeof payload.value !== typeof def.value)
          throw new Error("Cannot mix number and bigint in multiple_of check.");
        const isMultiple = typeof payload.value === "bigint" ? (
          // `value % 0n` throws, and nothing is a multiple of zero — the number branch already fails this way via NaN
          def.value !== BigInt(0) && payload.value % def.value === BigInt(0)
        ) : floatSafeRemainder(payload.value, def.value) === 0;
        if (isMultiple)
          return;
        payload.issues.push({
          origin: typeof payload.value,
          code: "not_multiple_of",
          divisor: def.value,
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckNumberFormat = /* @__PURE__ */ $constructor("$ZodCheckNumberFormat", (inst, def) => {
      $ZodCheck.init(inst, def);
      def.format = def.format || "float64";
      const isInt = def.format?.includes("int");
      const origin = isInt ? "int" : "number";
      const [minimum, maximum] = NUMBER_FORMAT_RANGES[def.format];
      inst._zod.check = (payload) => {
        const input2 = payload.value;
        if (isInt) {
          if (!Number.isInteger(input2)) {
            payload.issues.push({
              expected: origin,
              format: def.format,
              code: "invalid_type",
              continue: false,
              input: input2,
              inst
            });
            return;
          }
          if (!Number.isSafeInteger(input2)) {
            if (input2 > 0) {
              payload.issues.push({
                input: input2,
                code: "too_big",
                maximum: Number.MAX_SAFE_INTEGER,
                note: "Integers must be within the safe integer range.",
                inst,
                origin,
                inclusive: true,
                continue: !def.abort
              });
            } else {
              payload.issues.push({
                input: input2,
                code: "too_small",
                minimum: Number.MIN_SAFE_INTEGER,
                note: "Integers must be within the safe integer range.",
                inst,
                origin,
                inclusive: true,
                continue: !def.abort
              });
            }
            return;
          }
        }
        if (input2 < minimum) {
          payload.issues.push({
            origin: "number",
            input: input2,
            code: "too_small",
            minimum,
            inclusive: true,
            inst,
            continue: !def.abort
          });
        }
        if (input2 > maximum) {
          payload.issues.push({
            origin: "number",
            input: input2,
            code: "too_big",
            maximum,
            inclusive: true,
            inst,
            continue: !def.abort
          });
        }
      };
    });
    var $ZodCheckMaxLength = /* @__PURE__ */ $constructor("$ZodCheckMaxLength", (inst, def) => {
      var _a3;
      $ZodCheck.init(inst, def);
      (_a3 = inst._zod.def).when ?? (_a3.when = _whenHasLength);
      inst._zod.check = (payload) => {
        const input2 = payload.value;
        const units = input2.length;
        const length = typeof input2 === "string" && units > def.maximum ? codePointLength(input2) : units;
        if (length <= def.maximum)
          return;
        const origin = getLengthableOrigin(input2);
        payload.issues.push({
          origin,
          code: "too_big",
          maximum: def.maximum,
          inclusive: true,
          input: input2,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckMinLength = /* @__PURE__ */ $constructor("$ZodCheckMinLength", (inst, def) => {
      var _a3;
      $ZodCheck.init(inst, def);
      (_a3 = inst._zod.def).when ?? (_a3.when = _whenHasLength);
      inst._zod.check = (payload) => {
        const input2 = payload.value;
        const units = input2.length;
        const length = typeof input2 === "string" && units >= def.minimum && units < def.minimum * 2 ? codePointLength(input2) : units;
        if (length >= def.minimum)
          return;
        const origin = getLengthableOrigin(input2);
        payload.issues.push({
          origin,
          code: "too_small",
          minimum: def.minimum,
          inclusive: true,
          input: input2,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckLengthEquals = /* @__PURE__ */ $constructor("$ZodCheckLengthEquals", (inst, def) => {
      var _a3;
      $ZodCheck.init(inst, def);
      (_a3 = inst._zod.def).when ?? (_a3.when = _whenHasLength);
      inst._zod.check = (payload) => {
        const input2 = payload.value;
        const units = input2.length;
        const length = typeof input2 === "string" && units >= def.length && units <= def.length * 2 ? codePointLength(input2) : units;
        if (length === def.length)
          return;
        const origin = getLengthableOrigin(input2);
        const tooBig = length > def.length;
        payload.issues.push({
          origin,
          ...tooBig ? { code: "too_big", maximum: def.length } : { code: "too_small", minimum: def.length },
          inclusive: true,
          exact: true,
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckStringFormat = /* @__PURE__ */ $constructor("$ZodCheckStringFormat", (inst, def) => {
      var _a3, _b;
      $ZodCheck.init(inst, def);
      if (def.pattern)
        (_a3 = inst._zod).check ?? (_a3.check = (payload) => {
          def.pattern.lastIndex = 0;
          if (def.pattern.test(payload.value))
            return;
          payload.issues.push({
            origin: "string",
            code: "invalid_format",
            format: def.format,
            input: payload.value,
            ...def.pattern ? { pattern: def.pattern.toString() } : {},
            inst,
            continue: !def.abort
          });
        });
      else
        (_b = inst._zod).check ?? (_b.check = () => {
        });
    });
    var $ZodCheckRegex = /* @__PURE__ */ $constructor("$ZodCheckRegex", (inst, def) => {
      $ZodCheckStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        def.pattern.lastIndex = 0;
        if (def.pattern.test(payload.value))
          return;
        payload.issues.push({
          origin: "string",
          code: "invalid_format",
          format: "regex",
          input: payload.value,
          pattern: def.pattern.toString(),
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckLowerCase = /* @__PURE__ */ $constructor("$ZodCheckLowerCase", (inst, def) => {
      def.pattern ?? (def.pattern = lowercase);
      $ZodCheckStringFormat.init(inst, def);
    });
    var $ZodCheckUpperCase = /* @__PURE__ */ $constructor("$ZodCheckUpperCase", (inst, def) => {
      def.pattern ?? (def.pattern = uppercase);
      $ZodCheckStringFormat.init(inst, def);
    });
    var $ZodCheckIncludes = /* @__PURE__ */ $constructor("$ZodCheckIncludes", (inst, def) => {
      $ZodCheck.init(inst, def);
      const escapedRegex = escapeRegex(def.includes);
      const pattern = new RegExp(typeof def.position === "number" ? `^.{${def.position},}${escapedRegex}` : escapedRegex);
      def.pattern = pattern;
      inst._zod.check = (payload) => {
        if (payload.value.includes(def.includes, def.position))
          return;
        payload.issues.push({
          origin: "string",
          code: "invalid_format",
          format: "includes",
          includes: def.includes,
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckStartsWith = /* @__PURE__ */ $constructor("$ZodCheckStartsWith", (inst, def) => {
      $ZodCheck.init(inst, def);
      const pattern = new RegExp(`^${escapeRegex(def.prefix)}.*`);
      def.pattern ?? (def.pattern = pattern);
      inst._zod.check = (payload) => {
        if (payload.value.startsWith(def.prefix))
          return;
        payload.issues.push({
          origin: "string",
          code: "invalid_format",
          format: "starts_with",
          prefix: def.prefix,
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckEndsWith = /* @__PURE__ */ $constructor("$ZodCheckEndsWith", (inst, def) => {
      $ZodCheck.init(inst, def);
      const pattern = new RegExp(`.*${escapeRegex(def.suffix)}$`);
      def.pattern ?? (def.pattern = pattern);
      inst._zod.check = (payload) => {
        if (payload.value.endsWith(def.suffix))
          return;
        payload.issues.push({
          origin: "string",
          code: "invalid_format",
          format: "ends_with",
          suffix: def.suffix,
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodCheckOverwrite = /* @__PURE__ */ $constructor("$ZodCheckOverwrite", (inst, def) => {
      $ZodCheck.init(inst, def);
      inst._zod.check = (payload) => {
        payload.value = def.tx(payload.value);
      };
    });
    var Doc = class {
      constructor(args = [], closed = {}) {
        this.content = [];
        this.indent = 0;
        this.args = args;
        this.closed = closed;
      }
      // the compiler catches a child's throw and keeps writing into this doc, so the indent has to unwind with it
      indented(fn) {
        this.indent += 1;
        try {
          fn(this);
        } finally {
          this.indent -= 1;
        }
      }
      write(arg) {
        if (typeof arg === "function") {
          arg(this, { execution: "sync" });
          arg(this, { execution: "async" });
          return;
        }
        const content = arg;
        const lines = content.split("\n").filter((x) => x);
        const minIndent = Math.min(...lines.map((x) => x.length - x.trimStart().length));
        const dedented = lines.map((x) => x.slice(minIndent)).map((x) => " ".repeat(this.indent * 2) + x);
        for (const line of dedented) {
          this.content.push(line);
        }
      }
      compile() {
        const F = Function;
        const content = this?.content ?? [``];
        const factory = new F(...Object.keys(this.closed), `return function (${this.args.join(", ")}) {
${content.join("\n")}
};`);
        return factory(...Object.values(this.closed));
      }
    };
    var version = {
      major: 4,
      minor: 6,
      patch: 7
    };
    var $ZodType = /* @__PURE__ */ $constructor("$ZodType", (inst, def) => {
      var _a3;
      inst ?? (inst = {});
      inst._zod.def = def;
      inst._zod.bag = inst._zod.bag || {};
      inst._zod.version = version;
      const defChecks = inst._zod.def.checks;
      const checks = inst._zod.traits.has("$ZodCheck") ? [inst, ...defChecks ?? []] : defChecks?.length ? [...defChecks] : [];
      for (const ch of checks) {
        for (const fn of ch._zod.onattach) {
          fn(inst);
        }
      }
      if (checks.length === 0) {
        (_a3 = inst._zod).deferred ?? (_a3.deferred = []);
        inst._zod.deferred?.push(() => {
          inst._zod.run = inst._zod.parse;
        });
      } else {
        const runChecks = (payload, checks2, ctx) => {
          if (payload.memo)
            return payload;
          let isAborted = aborted(payload);
          let asyncResult;
          for (const ch of checks2) {
            if (ch._zod.def.when) {
              if (explicitlyAborted(payload))
                continue;
              const shouldRun = ch._zod.def.when(payload);
              if (!shouldRun)
                continue;
            } else if (isAborted) {
              continue;
            }
            const currLen = payload.issues.length;
            const _ = ch._zod.check(payload);
            if (_ instanceof Promise && ctx?.async === false) {
              throw new $ZodAsyncError();
            }
            if (asyncResult || _ instanceof Promise) {
              asyncResult = (asyncResult ?? Promise.resolve()).then(async () => {
                await _;
                const nextLen = payload.issues.length;
                if (nextLen === currLen)
                  return;
                attachSchema(payload.issues, currLen, inst);
                if (!isAborted)
                  isAborted = aborted(payload, currLen);
              });
            } else {
              const nextLen = payload.issues.length;
              if (nextLen === currLen)
                continue;
              attachSchema(payload.issues, currLen, inst);
              if (!isAborted)
                isAborted = aborted(payload, currLen);
            }
          }
          if (asyncResult) {
            return asyncResult.then(() => {
              return payload;
            });
          }
          return payload;
        };
        const handleCanaryResult = (canary, payload, ctx) => {
          if (aborted(canary)) {
            canary.aborted = true;
            return canary;
          }
          const checkResult = runChecks(payload, checks, ctx);
          if (checkResult instanceof Promise) {
            if (ctx.async === false)
              throw new $ZodAsyncError();
            return checkResult.then((checkResult2) => inst._zod.parse(checkResult2, ctx));
          }
          return inst._zod.parse(checkResult, ctx);
        };
        inst._zod.run = (payload, ctx) => {
          if (ctx.skipChecks) {
            return inst._zod.parse(payload, ctx);
          }
          if (ctx.direction === "backward") {
            const canary = inst._zod.parse({ value: payload.value, issues: [] }, { ...ctx, skipChecks: true });
            if (canary instanceof Promise) {
              return canary.then((canary2) => {
                return handleCanaryResult(canary2, payload, ctx);
              });
            }
            return handleCanaryResult(canary, payload, ctx);
          }
          const result2 = inst._zod.parse(payload, ctx);
          if (result2 instanceof Promise) {
            if (ctx.async === false)
              throw new $ZodAsyncError();
            return result2.then((result22) => runChecks(result22, checks, ctx));
          }
          return runChecks(result2, checks, ctx);
        };
      }
    }, {
      // Wrappers extend this by installing a richer factory over it; reading it eagerly would defeat the laziness.
      get "~standard"() {
        return hide(this, "~standard", standardProps(this));
      },
      set "~standard"(value) {
        own(this, "~standard", value);
      }
    });
    var toStandardResult = (r, ctx) => r.issues.length ? { issues: r.issues.map((iss) => finalizeIssue(iss, ctx, config())) } : { value: r.value };
    async function validateAsync2(inst, value) {
      const ctx = { async: true };
      return toStandardResult(await inst._zod.run({ value, issues: [] }, ctx), ctx);
    }
    function standardProps(inst) {
      return {
        validate: (value) => {
          const ctx = { async: false };
          try {
            const r = inst._zod.run({ value, issues: [] }, ctx);
            if (!(r instanceof Promise))
              return toStandardResult(r, ctx);
          } catch (_) {
          }
          return validateAsync2(inst, value);
        },
        vendor: "zod",
        version: 1
      };
    }
    var $ZodString = /* @__PURE__ */ $constructor("$ZodString", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.pattern = def.pattern ?? anyString;
      inst._zod.parse = (payload, _) => {
        if (def.coerce)
          try {
            payload.value = String(payload.value);
          } catch (_2) {
          }
        if (typeof payload.value === "string")
          return payload;
        payload.issues.push({
          expected: "string",
          code: "invalid_type",
          input: payload.value,
          inst
        });
        return payload;
      };
    });
    var $ZodStringFormat = /* @__PURE__ */ $constructor("$ZodStringFormat", (inst, def) => {
      $ZodCheckStringFormat.init(inst, def);
      $ZodString.init(inst, def);
    });
    var $ZodGUID = /* @__PURE__ */ $constructor("$ZodGUID", (inst, def) => {
      def.pattern ?? (def.pattern = guid);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodUUID = /* @__PURE__ */ $constructor("$ZodUUID", (inst, def) => {
      if (def.version) {
        const versionMap = {
          v1: 1,
          v2: 2,
          v3: 3,
          v4: 4,
          v5: 5,
          v6: 6,
          v7: 7,
          v8: 8
        };
        const v = versionMap[def.version];
        if (v === void 0)
          throw new Error(`Invalid UUID version: "${def.version}"`);
        def.pattern ?? (def.pattern = uuid(v));
      } else
        def.pattern ?? (def.pattern = uuid());
      $ZodStringFormat.init(inst, def);
    });
    var $ZodEmail = /* @__PURE__ */ $constructor("$ZodEmail", (inst, def) => {
      def.pattern ?? (def.pattern = email);
      $ZodStringFormat.init(inst, def);
    });
    var URL_BAD_FORMAT = 1;
    var URL_UNPARSEABLE = 2;
    function canParseURL(input2) {
      try {
        if (typeof URL !== "undefined" && typeof URL.canParse === "function")
          return URL.canParse(input2);
        new URL(input2);
        return true;
      } catch {
        return false;
      }
    }
    function validateURL(trimmed, def) {
      if (!("normalize" in def) && !("hostname" in def) && !("protocol" in def)) {
        return canParseURL(trimmed) || URL_UNPARSEABLE;
      }
      return parseURLObject(trimmed, def);
    }
    function parseURLObject(trimmed, def) {
      if (!def.normalize && def.protocol?.source === httpProtocol.source && !/^https?:\/\//i.test(trimmed)) {
        return URL_BAD_FORMAT;
      }
      try {
        if (typeof URL !== "undefined") {
          const URLStatic = URL;
          if (typeof URLStatic.parse === "function")
            return URLStatic.parse(trimmed) ?? URL_UNPARSEABLE;
        }
        return new URL(trimmed);
      } catch {
        return URL_UNPARSEABLE;
      }
    }
    var asciiTabOrNewline = /[\t\n\r]/g;
    function stripTabAndNewline(value) {
      return value.replace(asciiTabOrNewline, "");
    }
    function urlHostnameOk(url, hostname) {
      hostname.lastIndex = 0;
      return hostname.test(url.hostname);
    }
    function urlProtocolOk(url, protocol) {
      protocol.lastIndex = 0;
      return protocol.test(url.protocol.endsWith(":") ? url.protocol.slice(0, -1) : url.protocol);
    }
    var $ZodURL = /* @__PURE__ */ $constructor("$ZodURL", (inst, def) => {
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        try {
          const trimmed = payload.value.trim();
          const url = validateURL(trimmed, def);
          if (url === URL_BAD_FORMAT) {
            payload.issues.push({
              code: "invalid_format",
              format: "url",
              note: "Invalid URL format",
              input: payload.value,
              inst,
              continue: !def.abort
            });
            return;
          }
          if (url === URL_UNPARSEABLE) {
            payload.issues.push({
              code: "invalid_format",
              format: "url",
              input: payload.value,
              inst,
              continue: !def.abort
            });
            return;
          }
          if (url === true) {
            payload.value = stripTabAndNewline(trimmed);
            return;
          }
          if (def.hostname && !urlHostnameOk(url, def.hostname)) {
            payload.issues.push({
              code: "invalid_format",
              format: "url",
              note: "Invalid hostname",
              pattern: def.hostname.source,
              input: payload.value,
              inst,
              continue: !def.abort
            });
          }
          if (def.protocol && !urlProtocolOk(url, def.protocol)) {
            payload.issues.push({
              code: "invalid_format",
              format: "url",
              note: "Invalid protocol",
              pattern: def.protocol.source,
              input: payload.value,
              inst,
              continue: !def.abort
            });
          }
          payload.value = def.normalize ? url.href : stripTabAndNewline(trimmed);
          return;
        } catch (_) {
          payload.issues.push({
            code: "invalid_format",
            format: "url",
            input: payload.value,
            inst,
            continue: !def.abort
          });
        }
      };
    });
    var $ZodEmoji = /* @__PURE__ */ $constructor("$ZodEmoji", (inst, def) => {
      def.pattern ?? (def.pattern = emoji());
      $ZodStringFormat.init(inst, def);
    });
    var $ZodNanoID = /* @__PURE__ */ $constructor("$ZodNanoID", (inst, def) => {
      if (def.length !== void 0 && (!Number.isInteger(def.length) || def.length < 1))
        throw new Error(`Invalid nanoid length: ${def.length}`);
      def.pattern ?? (def.pattern = def.length === void 0 ? nanoid : nanoidOfLength(def.length));
      $ZodStringFormat.init(inst, def);
    });
    var $ZodCUID = /* @__PURE__ */ $constructor("$ZodCUID", (inst, def) => {
      def.pattern ?? (def.pattern = cuid);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodCUID2 = /* @__PURE__ */ $constructor("$ZodCUID2", (inst, def) => {
      def.pattern ?? (def.pattern = cuid2);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodULID = /* @__PURE__ */ $constructor("$ZodULID", (inst, def) => {
      def.pattern ?? (def.pattern = ulid);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodXID = /* @__PURE__ */ $constructor("$ZodXID", (inst, def) => {
      def.pattern ?? (def.pattern = xid);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodKSUID = /* @__PURE__ */ $constructor("$ZodKSUID", (inst, def) => {
      def.pattern ?? (def.pattern = ksuid);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodISODateTime = /* @__PURE__ */ $constructor("$ZodISODateTime", (inst, def) => {
      def.pattern ?? (def.pattern = datetime(def));
      $ZodStringFormat.init(inst, def);
    });
    var $ZodISODate = /* @__PURE__ */ $constructor("$ZodISODate", (inst, def) => {
      def.pattern ?? (def.pattern = date);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodISOTime = /* @__PURE__ */ $constructor("$ZodISOTime", (inst, def) => {
      def.pattern ?? (def.pattern = time(def));
      $ZodStringFormat.init(inst, def);
    });
    var $ZodISODuration = /* @__PURE__ */ $constructor("$ZodISODuration", (inst, def) => {
      def.pattern ?? (def.pattern = duration);
      $ZodStringFormat.init(inst, def);
    });
    var $ZodIPv4 = /* @__PURE__ */ $constructor("$ZodIPv4", (inst, def) => {
      def.pattern ?? (def.pattern = ipv4);
      $ZodStringFormat.init(inst, def);
    });
    var ipv6Alphabet = /^[0-9a-fA-F:.]+$/;
    function isValidIPv6(value) {
      if (!ipv6Alphabet.test(value))
        return false;
      return canParseURL(`http://[${value}]`);
    }
    var $ZodIPv6 = /* @__PURE__ */ $constructor("$ZodIPv6", (inst, def) => {
      def.pattern ?? (def.pattern = ipv6);
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        if (!isValidIPv6(payload.value)) {
          payload.issues.push({
            code: "invalid_format",
            format: "ipv6",
            input: payload.value,
            inst,
            continue: !def.abort
          });
        }
      };
    });
    var $ZodCIDRv4 = /* @__PURE__ */ $constructor("$ZodCIDRv4", (inst, def) => {
      def.pattern ?? (def.pattern = cidrv4);
      $ZodStringFormat.init(inst, def);
    });
    function isValidCIDRv6(value) {
      const parts = value.split("/");
      if (parts.length !== 2)
        return false;
      const [address, prefix] = parts;
      if (!prefix)
        return false;
      const prefixNum = Number(prefix);
      if (`${prefixNum}` !== prefix)
        return false;
      if (prefixNum < 0 || prefixNum > 128)
        return false;
      return isValidIPv6(address);
    }
    var $ZodCIDRv6 = /* @__PURE__ */ $constructor("$ZodCIDRv6", (inst, def) => {
      def.pattern ?? (def.pattern = cidrv6);
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        if (!isValidCIDRv6(payload.value)) {
          payload.issues.push({
            code: "invalid_format",
            format: "cidrv6",
            input: payload.value,
            inst,
            continue: !def.abort
          });
        }
      };
    });
    function isValidBase64(data) {
      if (data === "")
        return true;
      if (/\s/.test(data))
        return false;
      if (data.length % 4 !== 0)
        return false;
      try {
        atob(data);
        return true;
      } catch {
        return false;
      }
    }
    var base64Charset = /^[0-9a-zA-Z+/]*={0,2}$/;
    var $ZodBase64 = /* @__PURE__ */ $constructor("$ZodBase64", (inst, def) => {
      def.pattern ?? (def.pattern = base64Charset);
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        if (isValidBase64(payload.value))
          return;
        payload.issues.push({
          code: "invalid_format",
          format: "base64",
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var base64urlCharset = /^[A-Za-z0-9_-]*$/;
    function isValidBase64URL(data) {
      if (!base64urlCharset.test(data))
        return false;
      const base642 = data.replace(/[-_]/g, (c) => c === "-" ? "+" : "/");
      const padded = base642.padEnd(Math.ceil(base642.length / 4) * 4, "=");
      return isValidBase64(padded);
    }
    var $ZodBase64URL = /* @__PURE__ */ $constructor("$ZodBase64URL", (inst, def) => {
      def.pattern ?? (def.pattern = base64urlCharset);
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        if (isValidBase64URL(payload.value))
          return;
        payload.issues.push({
          code: "invalid_format",
          format: "base64url",
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodE164 = /* @__PURE__ */ $constructor("$ZodE164", (inst, def) => {
      def.pattern ?? (def.pattern = e164);
      $ZodStringFormat.init(inst, def);
    });
    function isValidJWT(token, algorithm = null) {
      try {
        const tokensParts = token.split(".");
        if (tokensParts.length !== 3)
          return false;
        const [header] = tokensParts;
        if (!header)
          return false;
        const parsedHeader = JSON.parse(atob(header));
        if ("typ" in parsedHeader && parsedHeader?.typ !== "JWT")
          return false;
        if (!parsedHeader.alg)
          return false;
        if (algorithm && (!("alg" in parsedHeader) || parsedHeader.alg !== algorithm))
          return false;
        return true;
      } catch {
        return false;
      }
    }
    var $ZodJWT = /* @__PURE__ */ $constructor("$ZodJWT", (inst, def) => {
      $ZodStringFormat.init(inst, def);
      inst._zod.check = (payload) => {
        if (isValidJWT(payload.value, def.alg))
          return;
        payload.issues.push({
          code: "invalid_format",
          format: "jwt",
          input: payload.value,
          inst,
          continue: !def.abort
        });
      };
    });
    var $ZodNumber = /* @__PURE__ */ $constructor("$ZodNumber", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.pattern = number;
      inst._zod.parse = (payload, _ctx) => {
        if (def.coerce)
          try {
            payload.value = Number(payload.value);
          } catch (_) {
          }
        const input2 = payload.value;
        if (typeof input2 === "number" && !Number.isNaN(input2) && Number.isFinite(input2)) {
          return payload;
        }
        const received = typeof input2 === "number" ? Number.isNaN(input2) ? "NaN" : !Number.isFinite(input2) ? String(input2) : void 0 : void 0;
        payload.issues.push({
          expected: "number",
          code: "invalid_type",
          input: input2,
          inst,
          ...received ? { received } : {}
        });
        return payload;
      };
    });
    var $ZodNumberFormat = /* @__PURE__ */ $constructor("$ZodNumberFormat", (inst, def) => {
      $ZodCheckNumberFormat.init(inst, def);
      $ZodNumber.init(inst, def);
    });
    var $ZodBoolean = /* @__PURE__ */ $constructor("$ZodBoolean", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.pattern = boolean;
      inst._zod.parse = (payload, _ctx) => {
        if (def.coerce)
          try {
            payload.value = Boolean(payload.value);
          } catch (_) {
          }
        const input2 = payload.value;
        if (typeof input2 === "boolean")
          return payload;
        payload.issues.push({
          expected: "boolean",
          code: "invalid_type",
          input: input2,
          inst
        });
        return payload;
      };
    });
    var $ZodUnknown = /* @__PURE__ */ $constructor("$ZodUnknown", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.parse = (payload) => payload;
    });
    var $ZodNever = /* @__PURE__ */ $constructor("$ZodNever", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.parse = (payload, _ctx) => {
        payload.issues.push({
          expected: "never",
          code: "invalid_type",
          input: payload.value,
          inst
        });
        return payload;
      };
    });
    function capSize(inst, size) {
      const caps = sizeCaps(inst._zod.def.checks);
      if (!caps.length)
        return;
      const cap = Math.min(...caps.map((c) => c[0]));
      const parse2 = inst._zod.parse;
      inst._zod.parse = (payload, ctx) => {
        const n = size(payload.value);
        if (n > cap && !ctx?.skipChecks && ctx?.direction !== "backward") {
          for (const [max, ch] of sizeCaps(inst._zod.def.checks)) {
            if (n > max && ch._zod.def.when(payload)) {
              const start = payload.issues.length;
              ch._zod.check(payload);
              payload.issues[start].continue = false;
              attachSchema(payload.issues, start, inst);
              return payload;
            }
          }
        }
        return parse2(payload, ctx);
      };
    }
    var arraySize = (input2) => Array.isArray(input2) ? input2.length : -1;
    function handleArrayResult(result2, final, index) {
      if (result2.issues.length) {
        final.issues.push(...prefixIssues(index, result2.issues));
      }
      final.value[index] = result2.value;
    }
    var $ZodArray = /* @__PURE__ */ $constructor("$ZodArray", (inst, def) => {
      $ZodType.init(inst, def);
      const memo2 = globalConfig.memoizer;
      memo2?.attach(inst);
      inst._zod.parse = (payload, ctx) => {
        const input2 = payload.value;
        if (!Array.isArray(input2)) {
          payload.issues.push({
            expected: "array",
            code: "invalid_type",
            input: input2,
            inst
          });
          return payload;
        }
        payload.value = memo2 ? memo2.alloc(inst, payload, Array(input2.length), ctx) : Array(input2.length);
        const proms = [];
        const abortEarly = ctx?.abortEarly;
        for (let i = 0; i < input2.length; i++) {
          const item = input2[i];
          const result2 = def.element._zod.run({
            value: item,
            issues: []
          }, ctx);
          if (result2 instanceof Promise) {
            proms.push(result2.then((result22) => handleArrayResult(result22, payload, i)));
          } else {
            handleArrayResult(result2, payload, i);
            if (abortEarly && result2.issues.length !== 0 && aborted(result2))
              break;
          }
        }
        if (proms.length) {
          return Promise.all(proms).then(() => payload);
        }
        return payload;
      };
      capSize(inst, arraySize);
    });
    function handlePropertyResult(result2, final, key, input2, optin, optout) {
      const isPresent = key in input2;
      const isOptionalOut = optout === "optional";
      if (!isPresent && isOptionalOut && optin === "optional") {
        return;
      }
      if (result2.issues.length) {
        if (optin !== void 0 && isOptionalOut && !isPresent) {
          return;
        }
        final.issues.push(...prefixIssues(key, result2.issues));
      }
      if (!isPresent && optin === void 0) {
        if (!result2.issues.length) {
          final.issues.push({
            code: "invalid_type",
            expected: "nonoptional",
            input: void 0,
            path: [key]
          });
        }
        return;
      }
      if (result2.value === void 0) {
        if (isPresent || optin === "defaulted" && !isOptionalOut) {
          final.value[key] = void 0;
        }
      } else {
        final.value[key] = result2.value;
      }
    }
    var NO_SYMBOL_KEYS = [];
    function normalizeDef(def) {
      const keys = Object.keys(def.shape);
      const ownSymbols = Object.getOwnPropertySymbols(def.shape);
      const symbolKeys = ownSymbols.length ? ownSymbols : NO_SYMBOL_KEYS;
      const allKeys = symbolKeys.length ? [...keys, ...symbolKeys] : keys;
      for (const k of allKeys) {
        if (!def.shape?.[k]?._zod?.traits?.has("$ZodType")) {
          throw new Error(`Invalid element at key "${String(k)}": expected a Zod schema`);
        }
      }
      const okeys = optionalKeys(def.shape);
      return {
        ...def,
        allKeys,
        symbolKeys,
        // string-only: handleCatchall matches it against `for...in`, which never yields a symbol
        keySet: new Set(keys),
        numKeys: keys.length,
        optionalKeys: new Set(okeys)
      };
    }
    function handleCatchall(proms, input2, payload, ctx, def, inst, abortEarly) {
      const unrecognized = [];
      const keySet = def.keySet;
      const _catchall = def.catchall._zod;
      const t = _catchall.def.type;
      const optin = _catchall.optin;
      const optout = _catchall.optout;
      let seen = 0;
      for (const key in input2) {
        if (abortEarly && payload.issues.length !== seen) {
          if (aborted(payload, seen))
            break;
          seen = payload.issues.length;
        }
        if (keySet.has(key))
          continue;
        if (key === "__proto__") {
          if (t === "never")
            unrecognized.push(key);
          continue;
        }
        if (t === "never") {
          unrecognized.push(key);
          continue;
        }
        const r = _catchall.run({ value: input2[key], issues: [] }, ctx);
        if (r instanceof Promise) {
          proms.push(r.then((r2) => handlePropertyResult(r2, payload, key, input2, optin, optout)));
        } else {
          handlePropertyResult(r, payload, key, input2, optin, optout);
        }
      }
      if (unrecognized.length) {
        payload.issues.push({
          code: "unrecognized_keys",
          keys: unrecognized,
          input: input2,
          inst,
          // Describes the shape of the input, not the validity of the parsed value, so it never aborts. The parse still fails; the schema's own checks just get to run first, and an enclosing intersection can reconcile the key against a sibling operand.
          continue: true
        });
      }
      if (!proms.length)
        return payload;
      return Promise.all(proms).then(() => {
        return payload;
      });
    }
    var $ZodObject = /* @__PURE__ */ $constructor("$ZodObject", (inst, def) => {
      $ZodType.init(inst, def);
      const desc = Object.getOwnPropertyDescriptor(def, "shape");
      const sh = desc?.get ? desc.get.raw : def.shape ?? {};
      if (sh) {
        const get = () => {
          const newSh = { ...sh };
          Object.defineProperty(def, "shape", { value: newSh });
          get.raw = newSh;
          return newSh;
        };
        get.raw = sh;
        Object.defineProperty(def, "shape", { get });
      }
      const _normalized = cached(() => normalizeDef(def));
      defineLazyInternal(inst, "propValues", (zod) => {
        const shape = zod.def.shape;
        const propValues = {};
        for (const key in shape) {
          const field = shape[key]._zod;
          if (field.values) {
            if (!Object.prototype.hasOwnProperty.call(propValues, key)) {
              assignProp(propValues, key, /* @__PURE__ */ new Set());
            }
            for (const v of field.values)
              propValues[key].add(v);
            if (field.optin !== void 0)
              propValues[key].add(void 0);
          }
        }
        return propValues;
      });
      const isObject2 = isObject;
      const catchall = def.catchall;
      let value;
      const memo2 = globalConfig.memoizer;
      memo2?.attach(inst);
      inst._zod.parse = (payload, ctx) => {
        value ?? (value = _normalized.value);
        const input2 = payload.value;
        if (!isObject2(input2)) {
          payload.issues.push({
            expected: "object",
            code: "invalid_type",
            input: input2,
            inst
          });
          return payload;
        }
        payload.value = memo2 ? memo2.alloc(inst, payload, {}, ctx) : {};
        const proms = [];
        const shape = value.shape;
        const abortEarly = ctx?.abortEarly;
        let seen = payload.issues.length;
        for (const key of value.allKeys) {
          if (abortEarly && payload.issues.length !== seen) {
            if (aborted(payload, seen))
              break;
            seen = payload.issues.length;
          }
          if (key === "__proto__")
            continue;
          const el = shape[key];
          const optin = el._zod.optin;
          const optout = el._zod.optout;
          const r = el._zod.run({ value: input2[key], issues: [] }, ctx);
          if (r instanceof Promise) {
            proms.push(r.then((r2) => handlePropertyResult(r2, payload, key, input2, optin, optout)));
          } else {
            handlePropertyResult(r, payload, key, input2, optin, optout);
          }
        }
        if (!catchall) {
          return proms.length ? Promise.all(proms).then(() => payload) : payload;
        }
        return handleCatchall(proms, input2, payload, ctx, _normalized.value, inst, abortEarly === true);
      };
    });
    var $ZodObjectJIT = /* @__PURE__ */ $constructor("$ZodObjectJIT", (inst, def) => {
      $ZodObject.init(inst, def);
      const superParse = inst._zod.parse;
      const _normalized = cached(() => normalizeDef(def));
      const memo2 = globalConfig.memoizer;
      const generateFastpass = (shape) => {
        const normalized = _normalized.value;
        const syms = normalized.symbolKeys;
        const doc = new Doc(["payload", "ctx"], { shape, inst, memo: memo2, syms });
        const parseStr = (k) => `shape[${k}]._zod.run({ value: input[${k}], issues: [] }, ctx)`;
        const prefixStr = (id, k) => `
          let ${id}_ab = false;
          for (let i = 0; i < ${id}.issues.length; i++) {
            const iss = ${id}.issues[i];
            iss.path = iss.path ? [${k}, ...iss.path] : [${k}];
            payload.issues.push(iss);
            if (iss.continue !== true) ${id}_ab = true;
          }
          if (${id}_ab && ctx && ctx.abortEarly) {
            payload.value = newResult;
            return payload;
          }`;
        doc.write(`const input = payload.value;`);
        const ids = /* @__PURE__ */ Object.create(null);
        let counter = 0;
        for (const key of normalized.allKeys) {
          ids[key] = `key_${counter++}`;
        }
        doc.write(memo2 ? `const newResult = memo.alloc(inst, payload, {}, ctx);` : `const newResult = {};`);
        for (const key of normalized.allKeys) {
          if (key === "__proto__")
            continue;
          const id = ids[key];
          const k = typeof key === "symbol" ? `syms[${syms.indexOf(key)}]` : esc(key);
          const isPresent = `${k} in input`;
          const schema = shape[key];
          const optin = schema?._zod?.optin;
          const isOptionalIn = optin !== void 0;
          const isOptionalOut = schema?._zod?.optout === "optional";
          doc.write(`const ${id} = ${parseStr(k)};`);
          if (isOptionalIn && isOptionalOut) {
            const assign = optin === "optional" ? `${id}_present` : `${id}.value !== undefined || ${id}_present`;
            doc.write(`
        const ${id}_present = ${isPresent};
        if (!${id}.issues.length || ${id}_present) {
          if (${id}.issues.length) {${prefixStr(id, k)}
          }

          if (${assign}) {
            newResult[${k}] = ${id}.value;
          }
        }

      `);
          } else if (!isOptionalIn) {
            doc.write(`
        const ${id}_present = ${isPresent};
        if (${id}.issues.length) {${prefixStr(id, k)}
        }
        if (!${id}_present && !${id}.issues.length) {
          payload.issues.push({
            code: "invalid_type",
            expected: "nonoptional",
            input: undefined,
            path: [${k}]
          });
          if (ctx && ctx.abortEarly) {
            payload.value = newResult;
            return payload;
          }
        }

        if (${id}_present) {
          newResult[${k}] = ${id}.value;
        }

      `);
          } else {
            doc.write(`
        if (${id}.issues.length) {${prefixStr(id, k)}
        }
      `);
            if (optin === "defaulted") {
              doc.write(`newResult[${k}] = ${id}.value;`);
            } else {
              doc.write(`
        if (${id}.value !== undefined || ${isPresent}) {
          newResult[${k}] = ${id}.value;
        }
      `);
            }
          }
        }
        doc.write(`payload.value = newResult;`);
        doc.write(`return payload;`);
        return doc.compile();
      };
      let fastpass;
      const isObject2 = isObject;
      const jit = !globalConfig.jitless;
      const allowsEval2 = allowsEval;
      const fastEnabled = jit && allowsEval2.value;
      const catchall = def.catchall;
      let value;
      inst._zod.parse = (payload, ctx) => {
        value ?? (value = _normalized.value);
        const input2 = payload.value;
        if (!isObject2(input2)) {
          payload.issues.push({
            expected: "object",
            code: "invalid_type",
            input: input2,
            inst
          });
          return payload;
        }
        if (jit && fastEnabled && ctx?.async === false && ctx.jitless !== true) {
          if (!fastpass)
            fastpass = generateFastpass(def.shape);
          payload = fastpass(payload, ctx);
          if (!catchall)
            return payload;
          return handleCatchall([], input2, payload, ctx, value, inst, ctx?.abortEarly === true);
        }
        return superParse(payload, ctx);
      };
    });
    function handleUnionResults(results, final, inst, ctx) {
      for (const result2 of results) {
        if (result2.issues.length === 0) {
          final.value = result2.value;
          return final;
        }
      }
      const nonaborted = results.filter((r) => !aborted(r));
      if (nonaborted.length === 1) {
        final.value = nonaborted[0].value;
        return nonaborted[0];
      }
      final.issues.push({
        code: "invalid_union",
        input: final.value,
        inst,
        errors: results.map((result2) => result2.issues.map((iss) => finalizeIssue(iss, ctx, config())))
      });
      return final;
    }
    var $ZodUnion = /* @__PURE__ */ $constructor("$ZodUnion", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "optin", (zod) => zod.def.options.some((o) => o._zod.optin === "defaulted") ? "defaulted" : zod.def.options.some((o) => o._zod.optin !== void 0) ? "optional" : void 0);
      defineLazyInternal(inst, "optout", (zod) => zod.def.options.some((o) => o._zod.optout === "optional") ? "optional" : void 0);
      defineLazyInternal(inst, "values", (zod) => {
        if (zod.def.options.every((o) => o._zod.values)) {
          return new Set(zod.def.options.flatMap((option) => Array.from(option._zod.values)));
        }
        return void 0;
      });
      defineLazyInternal(inst, "pattern", (zod) => {
        if (zod.def.options.every((o) => o._zod.pattern)) {
          const patterns = zod.def.options.map((o) => o._zod.pattern);
          return new RegExp(`^(${patterns.map((p) => cleanRegex(p.source)).join("|")})$`);
        }
        return void 0;
      });
      const first = def.options.length === 1 ? def.options[0]._zod.run : null;
      inst._zod.parse = (payload, ctx) => {
        if (first) {
          return first(payload, ctx);
        }
        let async = false;
        const results = [];
        for (const option of def.options) {
          const result2 = option._zod.run({
            value: payload.value,
            issues: []
          }, ctx);
          if (result2 instanceof Promise) {
            results.push(result2);
            async = true;
          } else {
            if (result2.issues.length === 0)
              return result2;
            results.push(result2);
          }
        }
        if (!async)
          return handleUnionResults(results, payload, inst, ctx);
        return Promise.all(results).then((results2) => {
          return handleUnionResults(results2, payload, inst, ctx);
        });
      };
    });
    var $ZodIntersection = /* @__PURE__ */ $constructor("$ZodIntersection", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.parse = (payload, ctx) => {
        const input2 = payload.value;
        const left = def.left._zod.run({ value: input2, issues: [] }, ctx);
        const right = def.right._zod.run({ value: input2, issues: [] }, ctx);
        const async = left instanceof Promise || right instanceof Promise;
        if (async) {
          return Promise.all([left, right]).then(([left2, right2]) => {
            return handleIntersectionResults(payload, left2, right2);
          });
        }
        return handleIntersectionResults(payload, left, right);
      };
    });
    function mergeValues(a, b) {
      if (a === b) {
        return { valid: true, data: a };
      }
      if (a instanceof Date && b instanceof Date && +a === +b) {
        return { valid: true, data: a };
      }
      if (isPlainObject(a) && isPlainObject(b)) {
        const bKeys = Object.keys(b);
        const sharedKeys = Object.keys(a).filter((key) => bKeys.indexOf(key) !== -1);
        const newObj = { ...a, ...b };
        if (Object.prototype.hasOwnProperty.call(newObj, "__proto__"))
          delete newObj.__proto__;
        for (const key of sharedKeys) {
          if (key === "__proto__")
            continue;
          const sharedValue = mergeValues(a[key], b[key]);
          if (!sharedValue.valid) {
            return {
              valid: false,
              mergeErrorPath: [key, ...sharedValue.mergeErrorPath]
            };
          }
          newObj[key] = sharedValue.data;
        }
        return { valid: true, data: newObj };
      }
      if (Array.isArray(a) && Array.isArray(b)) {
        if (a.length !== b.length) {
          return { valid: false, mergeErrorPath: [] };
        }
        const newArray = [];
        for (let index = 0; index < a.length; index++) {
          const itemA = a[index];
          const itemB = b[index];
          const sharedValue = mergeValues(itemA, itemB);
          if (!sharedValue.valid) {
            return {
              valid: false,
              mergeErrorPath: [index, ...sharedValue.mergeErrorPath]
            };
          }
          newArray.push(sharedValue.data);
        }
        return { valid: true, data: newArray };
      }
      return { valid: false, mergeErrorPath: [] };
    }
    function handleIntersectionResults(result2, left, right) {
      const unrecKeys = /* @__PURE__ */ new Map();
      let unrecIssue;
      const keyIssues = /* @__PURE__ */ new Map();
      const collect = (iss, side) => {
        let keys;
        if (iss.code === "unrecognized_keys" && !iss.path?.length) {
          unrecIssue ?? (unrecIssue = iss);
          keys = iss.keys;
        } else if (iss.code === "invalid_key" && iss.origin === "record" && iss.path?.length === 1) {
          const k = String(iss.path[0]);
          if (!keyIssues.has(k))
            keyIssues.set(k, iss);
          keys = [k];
        } else {
          return false;
        }
        for (const k of keys) {
          if (!unrecKeys.has(k))
            unrecKeys.set(k, {});
          unrecKeys.get(k)[side] = true;
        }
        return true;
      };
      for (const iss of left.issues) {
        if (!collect(iss, "l"))
          result2.issues.push(iss);
      }
      for (const iss of right.issues) {
        if (!collect(iss, "r"))
          result2.issues.push(iss);
      }
      const bothKeys = [...unrecKeys].filter(([, f]) => f.l && f.r).map(([k]) => k);
      if (bothKeys.length) {
        const aggregated = unrecIssue ? bothKeys.filter((k) => unrecIssue.keys.includes(k)) : [];
        if (aggregated.length)
          result2.issues.push({ ...unrecIssue, keys: aggregated });
        for (const k of bothKeys) {
          if (!aggregated.includes(k) && keyIssues.has(k))
            result2.issues.push(keyIssues.get(k));
        }
      }
      const merged = mergeValues(left.value, right.value);
      if (!merged.valid) {
        if (aborted(result2))
          return result2;
        throw new Error(`Unmergable intersection. Error path: ${JSON.stringify(merged.mergeErrorPath)}`);
      }
      result2.value = merged.data;
      return result2;
    }
    var $ZodEnum = /* @__PURE__ */ $constructor("$ZodEnum", (inst, def) => {
      $ZodType.init(inst, def);
      const values = getEnumValues(def.entries);
      const valuesSet = new Set(values);
      inst._zod.values = valuesSet;
      defineLazyInternal(inst, "pattern", (zod) => {
        const patternValues = getEnumValues(zod.def.entries).filter((k) => propertyKeyTypes.has(typeof k));
        return new RegExp(patternValues.length ? `^(${patternValues.map((o) => escapeRegex(o.toString())).join("|")})$` : "^[^\\s\\S]$");
      });
      inst._zod.parse = (payload, _ctx) => {
        const input2 = payload.value;
        if (valuesSet.has(input2)) {
          return payload;
        }
        payload.issues.push({
          code: "invalid_value",
          values,
          input: input2,
          inst
        });
        return payload;
      };
    });
    var $ZodTransform = /* @__PURE__ */ $constructor("$ZodTransform", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.optin = "optional";
      globalConfig.memoizer?.guard(inst);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          throw new $ZodEncodeError(inst.constructor.name);
        }
        const _out = def.transform(payload.value, payload);
        if (ctx.async) {
          const output2 = _out instanceof Promise ? _out : Promise.resolve(_out);
          return output2.then((output22) => {
            payload.value = output22;
            return payload;
          });
        }
        if (_out instanceof Promise) {
          throw new $ZodAsyncError();
        }
        payload.value = _out;
        return payload;
      };
    });
    function handleOptionalResult(payload, result2) {
      payload.value = result2.issues.length ? void 0 : result2.value;
      return payload;
    }
    var $ZodOptional = /* @__PURE__ */ $constructor("$ZodOptional", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "optin", (zod) => zod.def.innerType._zod.optin === "defaulted" ? "defaulted" : "optional");
      inst._zod.optout = "optional";
      defineLazyInternal(inst, "values", (zod) => {
        const values = zod.def.innerType._zod.values;
        return values ? /* @__PURE__ */ new Set([...values, void 0]) : void 0;
      });
      defineLazyInternal(inst, "pattern", (zod) => {
        const pattern = zod.def.innerType._zod.pattern;
        return pattern ? new RegExp(`^(${cleanRegex(pattern.source)})?$`) : void 0;
      });
      inst._zod.parse = (payload, ctx) => {
        if (payload.value === void 0) {
          if (def.innerType._zod.optin !== "defaulted")
            return payload;
          const result2 = def.innerType._zod.run({ value: payload.value, issues: [] }, ctx);
          if (result2 instanceof Promise)
            return result2.then((result22) => handleOptionalResult(payload, result22));
          return handleOptionalResult(payload, result2);
        }
        return def.innerType._zod.run(payload, ctx);
      };
    });
    var $ZodExactOptional = /* @__PURE__ */ $constructor("$ZodExactOptional", (inst, def) => {
      $ZodOptional.init(inst, def);
      defineLazyInternal(inst, "values", (zod) => zod.def.innerType._zod.values);
      defineLazyInternal(inst, "pattern", (zod) => zod.def.innerType._zod.pattern);
      inst._zod.parse = (payload, ctx) => {
        return def.innerType._zod.run(payload, ctx);
      };
    });
    var $ZodNullable = /* @__PURE__ */ $constructor("$ZodNullable", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "optin", (zod) => zod.def.innerType._zod.optin);
      defineLazyInternal(inst, "optout", (zod) => zod.def.innerType._zod.optout);
      defineLazyInternal(inst, "pattern", (zod) => {
        const pattern = zod.def.innerType._zod.pattern;
        return pattern ? new RegExp(`^(${cleanRegex(pattern.source)}|null)$`) : void 0;
      });
      defineLazyInternal(inst, "values", (zod) => {
        return zod.def.innerType._zod.values ? /* @__PURE__ */ new Set([...zod.def.innerType._zod.values, null]) : void 0;
      });
      inst._zod.parse = (payload, ctx) => {
        if (payload.value === null)
          return payload;
        return def.innerType._zod.run(payload, ctx);
      };
    });
    var $ZodDefault = /* @__PURE__ */ $constructor("$ZodDefault", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.optin = "defaulted";
      defineLazyInternal(inst, "values", (zod) => zod.def.innerType._zod.values);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          return def.innerType._zod.run(payload, ctx);
        }
        if (payload.value === void 0) {
          payload.value = def.defaultValue;
          return payload;
        }
        const result2 = def.innerType._zod.run(payload, ctx);
        if (result2 instanceof Promise) {
          return result2.then((result22) => handleDefaultResult(result22, def));
        }
        return handleDefaultResult(result2, def);
      };
    });
    function handleDefaultResult(payload, def) {
      if (payload.value === void 0) {
        payload.value = def.defaultValue;
      }
      return payload;
    }
    var $ZodPrefault = /* @__PURE__ */ $constructor("$ZodPrefault", (inst, def) => {
      $ZodType.init(inst, def);
      inst._zod.optin = "defaulted";
      defineLazyInternal(inst, "values", (zod) => zod.def.innerType._zod.values);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          return def.innerType._zod.run(payload, ctx);
        }
        if (payload.value === void 0) {
          payload.value = def.defaultValue;
        }
        return def.innerType._zod.run(payload, ctx);
      };
    });
    var $ZodNonOptional = /* @__PURE__ */ $constructor("$ZodNonOptional", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "values", (zod) => {
        const v = zod.def.innerType._zod.values;
        return v ? new Set([...v].filter((x) => x !== void 0)) : void 0;
      });
      inst._zod.parse = (payload, ctx) => {
        const result2 = def.innerType._zod.run(payload, ctx);
        if (result2 instanceof Promise) {
          return result2.then((result22) => handleNonOptionalResult(result22, inst));
        }
        return handleNonOptionalResult(result2, inst);
      };
    });
    function handleNonOptionalResult(payload, inst) {
      if (!payload.issues.length && payload.value === void 0) {
        payload.issues.push({
          code: "invalid_type",
          expected: "nonoptional",
          input: payload.value,
          inst
        });
      }
      return payload;
    }
    function handleCatchResult(payload, result2, def, ctx) {
      if (!result2.issues.length) {
        payload.value = result2.value;
        if (result2.memo)
          payload.memo = true;
        return payload;
      }
      payload.value = def.catchValue({
        ...result2,
        value: payload.value,
        error: {
          issues: result2.issues.map((iss) => finalizeIssue(iss, ctx, config()))
        },
        input: payload.value
      });
      return payload;
    }
    var $ZodCatch = /* @__PURE__ */ $constructor("$ZodCatch", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "optin", (zod) => zod.def.innerType._zod.optin === "defaulted" ? "defaulted" : "optional");
      defineLazyInternal(inst, "optout", (zod) => zod.def.innerType._zod.optout);
      defineLazyInternal(inst, "values", (zod) => zod.def.innerType._zod.values);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          return def.innerType._zod.run(payload, ctx);
        }
        const result2 = def.innerType._zod.run({ value: payload.value, issues: [] }, ctx);
        if (result2 instanceof Promise) {
          return result2.then((result22) => handleCatchResult(payload, result22, def, ctx));
        }
        return handleCatchResult(payload, result2, def, ctx);
      };
    });
    var $ZodPipe = /* @__PURE__ */ $constructor("$ZodPipe", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "values", (zod) => zod.def.in._zod.values);
      defineLazyInternal(inst, "optin", (zod) => zod.def.in._zod.optin);
      defineLazyInternal(inst, "optout", (zod) => zod.def.out._zod.optout);
      defineLazyInternal(inst, "propValues", (zod) => zod.def.in._zod.propValues);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          const right = def.out._zod.run(payload, ctx);
          if (right instanceof Promise) {
            return right.then((right2) => handlePipeResult(right2, def.in, ctx));
          }
          return handlePipeResult(right, def.in, ctx);
        }
        const left = def.in._zod.run(payload, ctx);
        if (left instanceof Promise) {
          return left.then((left2) => handlePipeResult(left2, def.out, ctx));
        }
        return handlePipeResult(left, def.out, ctx);
      };
    });
    function handlePipeResult(left, next, ctx) {
      if (left.issues.some((iss) => iss.code !== "unrecognized_keys")) {
        left.aborted = true;
        return left;
      }
      return next._zod.run({ value: left.value, issues: left.issues }, ctx);
    }
    var $ZodReadonly = /* @__PURE__ */ $constructor("$ZodReadonly", (inst, def) => {
      $ZodType.init(inst, def);
      defineLazyInternal(inst, "propValues", (zod) => zod.def.innerType._zod.propValues);
      defineLazyInternal(inst, "values", (zod) => zod.def.innerType._zod.values);
      defineLazyInternal(inst, "optin", (zod) => zod.def.innerType?._zod?.optin);
      defineLazyInternal(inst, "optout", (zod) => zod.def.innerType?._zod?.optout);
      inst._zod.parse = (payload, ctx) => {
        if (ctx.direction === "backward") {
          return def.innerType._zod.run(payload, ctx);
        }
        const result2 = def.innerType._zod.run(payload, ctx);
        if (result2 instanceof Promise) {
          return result2.then(handleReadonlyResult);
        }
        return handleReadonlyResult(result2);
      };
    });
    function handleReadonlyResult(payload) {
      if (!payload.memo)
        payload.value = Object.freeze(payload.value);
      return payload;
    }
    var $ZodCustom = /* @__PURE__ */ $constructor("$ZodCustom", (inst, def) => {
      $ZodCheck.init(inst, def);
      $ZodType.init(inst, def);
      inst._zod.parse = (payload, _) => {
        return payload;
      };
      inst._zod.check = (payload) => {
        const input2 = payload.value;
        const r = def.fn(input2);
        if (r instanceof Promise) {
          return r.then((r2) => handleRefineResult(r2, payload, input2, inst));
        }
        handleRefineResult(r, payload, input2, inst);
        return;
      };
    });
    function handleRefineResult(result2, payload, input2, inst) {
      if (!result2) {
        const _iss = {
          code: "custom",
          input: input2,
          inst,
          // incorporates params.error into issue reporting
          path: [...inst._zod.def.path ?? []],
          // incorporates params.error into issue reporting
          continue: !inst._zod.def.abort
          // params: inst._zod.def.params,
        };
        if (inst._zod.def.params)
          _iss.params = inst._zod.def.params;
        payload.issues.push(issue(_iss));
      }
    }
    var $ZodCyclicError = class extends Error {
      constructor() {
        super(`Cannot parse a reference cycle that closes through a transform`);
        this.name = "ZodCyclicError";
      }
    };
    var STATE = "~memo";
    var NO_ISSUES = [];
    function isRef(value) {
      return value !== null && typeof value === "object";
    }
    function cloneIssues(issues) {
      return issues.map((iss) => iss.path ? { ...iss, path: iss.path.slice() } : { ...iss });
    }
    var recursive = /* @__PURE__ */ new WeakMap();
    var NONE = 0;
    var ASSUMED = 1;
    var PROVEN = 2;
    function isRecursive(inst, stack, resolve) {
      const cached2 = recursive.get(inst);
      if (cached2 !== void 0)
        return cached2 ? PROVEN : NONE;
      if (stack.has(inst))
        return PROVEN;
      stack.add(inst);
      let result2 = NONE;
      const check = (child) => {
        if (result2 !== PROVEN && child?._zod) {
          const answer = isRecursive(child, stack, resolve);
          if (answer > result2)
            result2 = answer;
        }
      };
      const shape = (sh, spread) => {
        let answer = NONE;
        for (const key of Reflect.ownKeys(sh)) {
          const desc = Object.getOwnPropertyDescriptor(sh, key);
          if (spread && !desc.enumerable)
            continue;
          const child = desc.get ? ASSUMED : desc.value?._zod ? isRecursive(desc.value, stack, resolve) : NONE;
          if (child > answer)
            answer = child;
        }
        return answer;
      };
      const merge2 = (answer) => {
        if (answer > result2)
          result2 = answer;
      };
      const def = inst._zod.def;
      const kind = def.type;
      switch (kind) {
        case "object": {
          const raw = rawShape(def);
          merge2(raw ? shape(raw, true) : ASSUMED);
          check(def.catchall);
          break;
        }
        case "array":
          check(def.element);
          break;
        case "tuple":
          for (const el of def.items)
            check(el);
          check(def.rest);
          break;
        case "record":
        case "map":
          check(def.keyType);
          check(def.valueType);
          break;
        case "set":
          check(def.valueType);
          break;
        case "union":
          for (const el of def.options)
            check(el);
          break;
        case "intersection":
          check(def.left);
          check(def.right);
          break;
        case "optional":
        case "nullable":
        case "default":
        case "prefault":
        case "catch":
        case "readonly":
        case "nonoptional":
        case "promise":
        case "success":
          check(def.innerType);
          break;
        case "pipe":
          check(def.in);
          check(def.out);
          break;
        case "function":
          check(def.input);
          check(def.output);
          break;
        // `$ZodLazy` caches its inner on the def, so a resolved edge is followed exactly
        case "lazy": {
          const inner = def._cachedInner ?? (resolve ? inst._zod.innerType : void 0);
          merge2(inner ? isRecursive(inner, stack, false) : ASSUMED);
          break;
        }
        // a leaf by choice: `parts` are regex fragments, not data positions
        case "template_literal":
        // leaves
        case "string":
        case "number":
        case "int":
        case "boolean":
        case "bigint":
        case "symbol":
        case "undefined":
        case "null":
        case "void":
        case "never":
        case "any":
        case "unknown":
        case "date":
        case "nan":
        case "enum":
        case "literal":
        case "file":
        case "transform":
        case "custom":
          break;
        default: {
          kind;
          for (const key in def) {
            const desc = Object.getOwnPropertyDescriptor(def, key);
            if (!desc || desc.get)
              continue;
            const value = desc.value;
            if (!value || typeof value !== "object")
              continue;
            if (value._zod)
              check(value);
            else if (Array.isArray(value))
              for (const el of value)
                check(el);
          }
        }
      }
      stack.delete(inst);
      return settle(inst, result2);
    }
    function settle(inst, answer) {
      if (answer !== ASSUMED)
        recursive.set(inst, answer === PROVEN);
      return answer;
    }
    function bucketFor(state, inst) {
      let bucket = state.buckets.get(inst);
      if (!bucket) {
        bucket = /* @__PURE__ */ new WeakMap();
        state.buckets.set(inst, bucket);
      }
      return bucket;
    }
    var handoff;
    var open = [];
    var memo = {
      alloc(_inst, payload, empty) {
        const bucket = handoff;
        if (!bucket)
          return empty;
        handoff = void 0;
        const entry = { value: empty, issues: null };
        bucket.set(payload.value, entry);
        open.push(entry);
        return empty;
      },
      guard(inst) {
        var _a3;
        (_a3 = inst._zod).deferred ?? (_a3.deferred = []);
        inst._zod.deferred.push(() => {
          const base = inst._zod.parse;
          const wrapped = (payload, ctx) => {
            if (ctx.direction !== "backward" && isBackEdge(ctx, payload.value))
              throw new $ZodCyclicError();
            return base(payload, ctx);
          };
          inst._zod.parse = wrapped;
          if (inst._zod.run === base)
            inst._zod.run = wrapped;
        });
      },
      attach(inst) {
        var _a3;
        let isRecursiveInst;
        let rechecked = false;
        let lastCtx;
        let lastBucket;
        (_a3 = inst._zod).deferred ?? (_a3.deferred = []);
        inst._zod.deferred.push(() => {
          const base = inst._zod.parse;
          const wrapped = (payload, ctx) => {
            if (isRecursiveInst === void 0) {
              const walked = isRecursive(inst, /* @__PURE__ */ new Set(), false);
              if (walked === NONE) {
                inst._zod.parse = base;
                if (inst._zod.run === wrapped)
                  inst._zod.run = base;
                return base(payload, ctx);
              }
              if (walked === PROVEN || rechecked)
                isRecursiveInst = true;
              else
                rechecked = true;
            }
            const input2 = payload.value;
            if (!isRef(input2))
              return base(payload, ctx);
            let state = ctx[STATE];
            if (!state) {
              state = { buckets: /* @__PURE__ */ new WeakMap(), backEdges: void 0 };
              ctx[STATE] = state;
            }
            let bucket;
            if (lastCtx === ctx) {
              bucket = lastBucket;
            } else {
              bucket = bucketFor(state, inst);
              lastCtx = ctx;
              lastBucket = bucket;
            }
            const hit = bucket.get(input2);
            if (hit) {
              payload.value = hit.value;
              if (hit.issues) {
                if (hit.issues.length)
                  payload.issues.push(...cloneIssues(hit.issues));
              } else {
                payload.memo = true;
                state.backEdges ?? (state.backEdges = /* @__PURE__ */ new WeakSet());
                state.backEdges.add(hit.value);
              }
              return payload;
            }
            handoff = bucket;
            const depth = open.length;
            const result2 = base(payload, ctx);
            handoff = void 0;
            const entry = open.length > depth ? open.pop() : void 0;
            if (result2 instanceof Promise) {
              return result2.then((r) => {
                if (entry)
                  entry.issues = r.issues.length ? cloneIssues(r.issues) : NO_ISSUES;
                return r;
              });
            }
            if (entry)
              entry.issues = result2.issues.length ? cloneIssues(result2.issues) : NO_ISSUES;
            return result2;
          };
          inst._zod.parse = wrapped;
          if (inst._zod.run === base)
            inst._zod.run = wrapped;
        });
      }
    };
    function memoizer() {
      return memo;
    }
    function isBackEdge(ctx, value) {
      const backEdges = ctx[STATE]?.backEdges;
      return backEdges !== void 0 && isRef(value) && backEdges.has(value);
    }
    var error = () => {
      const Sizable = {
        string: { unit: "characters", verb: "to have" },
        file: { unit: "bytes", verb: "to have" },
        array: { unit: "items", verb: "to have" },
        set: { unit: "items", verb: "to have" },
        map: { unit: "entries", verb: "to have" }
      };
      function getSizing(origin) {
        return Sizable[origin] ?? null;
      }
      const FormatDictionary = {
        regex: "input",
        email: "email address",
        url: "URL",
        emoji: "emoji",
        uuid: "UUID",
        uuidv4: "UUIDv4",
        uuidv6: "UUIDv6",
        nanoid: "nanoid",
        guid: "GUID",
        cuid: "cuid",
        cuid2: "cuid2",
        ulid: "ULID",
        xid: "XID",
        ksuid: "KSUID",
        datetime: "ISO datetime",
        date: "ISO date",
        time: "ISO time",
        duration: "ISO duration",
        ipv4: "IPv4 address",
        ipv6: "IPv6 address",
        mac: "MAC address",
        cidrv4: "IPv4 range",
        cidrv6: "IPv6 range",
        base64: "base64-encoded string",
        base64url: "base64url-encoded string",
        json_string: "JSON string",
        e164: "E.164 number",
        currency_code: "currency code",
        credit_card: "credit card number",
        iban: "IBAN",
        jwt: "JWT",
        template_literal: "input"
      };
      const TypeDictionary = {
        // Compatibility: "nan" -> "NaN" for display
        nan: "NaN"
        // All other type names omitted - they fall back to raw values via ?? operator
      };
      function getTypeName(type, input2) {
        if (type === "number" && typeof input2 === "number" && !Number.isFinite(input2)) {
          return String(input2);
        }
        return TypeDictionary[type] ?? type;
      }
      return (issue2) => {
        switch (issue2.code) {
          case "invalid_type": {
            const expected = getTypeName(issue2.expected);
            const receivedType = parsedType(issue2.input);
            const received = getTypeName(receivedType, issue2.input);
            return `Invalid input: expected ${expected}, received ${received}`;
          }
          case "invalid_value":
            if (issue2.values.length === 1)
              return `Invalid input: expected ${stringifyPrimitive(issue2.values[0])}`;
            return `Invalid option: expected one of ${joinValues(issue2.values, "|")}`;
          case "too_big": {
            const adj = issue2.exact ? "exactly " : issue2.inclusive ? "<=" : "<";
            const sizing = getSizing(issue2.origin);
            if (sizing)
              return `Too big: expected ${issue2.origin ?? "value"} to have ${adj}${issue2.maximum.toString()} ${sizing.unit ?? "elements"}`;
            return `Too big: expected ${issue2.origin ?? "value"} to be ${adj}${issue2.maximum.toString()}`;
          }
          case "too_small": {
            const adj = issue2.exact ? "exactly " : issue2.inclusive ? ">=" : ">";
            const sizing = getSizing(issue2.origin);
            if (sizing) {
              return `Too small: expected ${issue2.origin} to have ${adj}${issue2.minimum.toString()} ${sizing.unit}`;
            }
            return `Too small: expected ${issue2.origin} to be ${adj}${issue2.minimum.toString()}`;
          }
          case "invalid_format": {
            const _issue = issue2;
            if (_issue.format === "starts_with") {
              return `Invalid string: must start with "${_issue.prefix}"`;
            }
            if (_issue.format === "ends_with")
              return `Invalid string: must end with "${_issue.suffix}"`;
            if (_issue.format === "includes")
              return `Invalid string: must include "${_issue.includes}"`;
            if (_issue.format === "regex")
              return `Invalid string: must match pattern ${_issue.pattern}`;
            return `Invalid ${FormatDictionary[_issue.format] ?? issue2.format}`;
          }
          case "not_multiple_of":
            return `Invalid number: must be a multiple of ${issue2.divisor}`;
          case "unrecognized_keys":
            return `Unrecognized key${issue2.keys.length > 1 ? "s" : ""}: ${joinValues(issue2.keys, ", ")}`;
          case "invalid_key":
            return `Invalid key in ${issue2.origin}`;
          case "invalid_union":
            if (issue2.options && Array.isArray(issue2.options) && issue2.options.length > 0) {
              const opts = issue2.options.map((o) => `'${o}'`).join(" | ");
              return `Invalid discriminator value. Expected ${opts}`;
            }
            if (issue2.inclusive === false) {
              return "Invalid input: more than one option matched";
            }
            return "Invalid input";
          case "invalid_element":
            return `Invalid value in ${issue2.origin}`;
          default:
            return `Invalid input`;
        }
      };
    };
    function en_default() {
      return {
        localeError: error()
      };
    }
    var _a2;
    var $ZodRegistry = class {
      constructor() {
        this._map = /* @__PURE__ */ new WeakMap();
        this._idmap = /* @__PURE__ */ new Map();
      }
      add(schema, ..._meta) {
        const meta2 = _meta[0];
        this._map.set(schema, meta2);
        if (meta2 && typeof meta2 === "object" && "id" in meta2) {
          this._idmap.set(meta2.id, schema);
        }
        return this;
      }
      clear() {
        this._map = /* @__PURE__ */ new WeakMap();
        this._idmap = /* @__PURE__ */ new Map();
        return this;
      }
      remove(schema) {
        const meta2 = this._map.get(schema);
        if (meta2 && typeof meta2 === "object" && "id" in meta2) {
          this._idmap.delete(meta2.id);
        }
        this._map.delete(schema);
        return this;
      }
      get(schema) {
        const p = schema._zod.parent;
        if (p) {
          const pm = { ...this.get(p) ?? {} };
          delete pm.id;
          const f = { ...pm, ...this._map.get(schema) };
          return Object.keys(f).length ? f : void 0;
        }
        return this._map.get(schema);
      }
      has(schema) {
        return this._map.has(schema);
      }
    };
    function registry() {
      return new $ZodRegistry();
    }
    (_a2 = globalThis).__zod_globalRegistry ?? (_a2.__zod_globalRegistry = registry());
    var globalRegistry = globalThis.__zod_globalRegistry;
    function snapshotChecks(def) {
      if (def.checks)
        def.checks = [...def.checks];
      return def;
    }
    // @__NO_SIDE_EFFECTS__
    function _string(Class2, params) {
      return new Class2(snapshotChecks({ type: "string", ...normalizeParams(params) }));
    }
    // @__NO_SIDE_EFFECTS__
    function _email(Class2, params) {
      return new Class2({
        type: "string",
        format: "email",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _guid(Class2, params) {
      return new Class2({
        type: "string",
        format: "guid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _uuid(Class2, params) {
      return new Class2({
        type: "string",
        format: "uuid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _uuidv4(Class2, params) {
      return new Class2({
        type: "string",
        format: "uuid",
        check: "string_format",
        abort: false,
        version: "v4",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _uuidv6(Class2, params) {
      return new Class2({
        type: "string",
        format: "uuid",
        check: "string_format",
        abort: false,
        version: "v6",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _uuidv7(Class2, params) {
      return new Class2({
        type: "string",
        format: "uuid",
        check: "string_format",
        abort: false,
        version: "v7",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _url(Class2, params) {
      return new Class2({
        type: "string",
        format: "url",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _emoji2(Class2, params) {
      return new Class2({
        type: "string",
        format: "emoji",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _nanoid(Class2, params) {
      return new Class2({
        type: "string",
        format: "nanoid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _cuid(Class2, params) {
      return new Class2({
        type: "string",
        format: "cuid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _cuid2(Class2, params) {
      return new Class2({
        type: "string",
        format: "cuid2",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _ulid(Class2, params) {
      return new Class2({
        type: "string",
        format: "ulid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _xid(Class2, params) {
      return new Class2({
        type: "string",
        format: "xid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _ksuid(Class2, params) {
      return new Class2({
        type: "string",
        format: "ksuid",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _ipv4(Class2, params) {
      return new Class2({
        type: "string",
        format: "ipv4",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _ipv6(Class2, params) {
      return new Class2({
        type: "string",
        format: "ipv6",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _cidrv4(Class2, params) {
      return new Class2({
        type: "string",
        format: "cidrv4",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _cidrv6(Class2, params) {
      return new Class2({
        type: "string",
        format: "cidrv6",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _base64(Class2, params) {
      return new Class2({
        type: "string",
        format: "base64",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _base64url(Class2, params) {
      return new Class2({
        type: "string",
        format: "base64url",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _e164(Class2, params) {
      return new Class2({
        type: "string",
        format: "e164",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _jwt(Class2, params) {
      return new Class2({
        type: "string",
        format: "jwt",
        check: "string_format",
        abort: false,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _isoDateTime(Class2, params) {
      return new Class2({
        type: "string",
        format: "datetime",
        check: "string_format",
        offset: false,
        local: false,
        precision: null,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _isoDate(Class2, params) {
      return new Class2({
        type: "string",
        format: "date",
        check: "string_format",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _isoTime(Class2, params) {
      return new Class2({
        type: "string",
        format: "time",
        check: "string_format",
        precision: null,
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _isoDuration(Class2, params) {
      return new Class2({
        type: "string",
        format: "duration",
        check: "string_format",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _number(Class2, params) {
      return new Class2(snapshotChecks({ type: "number", checks: [], ...normalizeParams(params) }));
    }
    // @__NO_SIDE_EFFECTS__
    function _int(Class2, params) {
      return new Class2({
        type: "number",
        check: "number_format",
        abort: false,
        format: "safeint",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _boolean(Class2, params) {
      return new Class2({
        type: "boolean",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _unknown(Class2) {
      return new Class2({
        type: "unknown"
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _never(Class2, params) {
      return new Class2({
        type: "never",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _lt(value, params) {
      return new $ZodCheckLessThan({
        check: "less_than",
        ...normalizeParams(params),
        value,
        inclusive: false
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _lte(value, params) {
      return new $ZodCheckLessThan({
        check: "less_than",
        ...normalizeParams(params),
        value,
        inclusive: true
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _gt(value, params) {
      return new $ZodCheckGreaterThan({
        check: "greater_than",
        ...normalizeParams(params),
        value,
        inclusive: false
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _gte(value, params) {
      return new $ZodCheckGreaterThan({
        check: "greater_than",
        ...normalizeParams(params),
        value,
        inclusive: true
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _multipleOf(value, params) {
      return new $ZodCheckMultipleOf({
        check: "multiple_of",
        ...normalizeParams(params),
        value
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _maxLength(maximum, params) {
      const ch = new $ZodCheckMaxLength({
        check: "max_length",
        ...normalizeParams(params),
        maximum
      });
      return ch;
    }
    // @__NO_SIDE_EFFECTS__
    function _minLength(minimum, params) {
      return new $ZodCheckMinLength({
        check: "min_length",
        ...normalizeParams(params),
        minimum
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _length(length, params) {
      return new $ZodCheckLengthEquals({
        check: "length_equals",
        ...normalizeParams(params),
        length
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _regex(pattern, params) {
      return new $ZodCheckRegex({
        check: "string_format",
        format: "regex",
        ...normalizeParams(params),
        pattern
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _lowercase(params) {
      return new $ZodCheckLowerCase({
        check: "string_format",
        format: "lowercase",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _uppercase(params) {
      return new $ZodCheckUpperCase({
        check: "string_format",
        format: "uppercase",
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _includes(includes, params) {
      return new $ZodCheckIncludes({
        check: "string_format",
        format: "includes",
        ...normalizeParams(params),
        includes
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _startsWith(prefix, params) {
      return new $ZodCheckStartsWith({
        check: "string_format",
        format: "starts_with",
        ...normalizeParams(params),
        prefix
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _endsWith(suffix, params) {
      return new $ZodCheckEndsWith({
        check: "string_format",
        format: "ends_with",
        ...normalizeParams(params),
        suffix
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _overwrite(tx) {
      return new $ZodCheckOverwrite({
        check: "overwrite",
        tx
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _normalize(form) {
      return /* @__PURE__ */ _overwrite((input2) => input2.normalize(form));
    }
    // @__NO_SIDE_EFFECTS__
    function _trim() {
      return /* @__PURE__ */ _overwrite((input2) => input2.trim());
    }
    // @__NO_SIDE_EFFECTS__
    function _toLowerCase() {
      return /* @__PURE__ */ _overwrite((input2) => input2.toLowerCase());
    }
    // @__NO_SIDE_EFFECTS__
    function _toUpperCase() {
      return /* @__PURE__ */ _overwrite((input2) => input2.toUpperCase());
    }
    // @__NO_SIDE_EFFECTS__
    function _slugify() {
      return /* @__PURE__ */ _overwrite((input2) => slugify(input2));
    }
    // @__NO_SIDE_EFFECTS__
    function _array(Class2, element, params) {
      return new Class2({
        type: "array",
        element,
        // get element() {
        //   return element;
        // },
        ...normalizeParams(params)
      });
    }
    // @__NO_SIDE_EFFECTS__
    function _refine(Class2, fn, _params) {
      const schema = new Class2({
        type: "custom",
        check: "custom",
        fn,
        ...normalizeParams(_params)
      });
      return schema;
    }
    // @__NO_SIDE_EFFECTS__
    function _superRefine(fn, params) {
      const ch = /* @__PURE__ */ _check((payload) => {
        payload.addIssue = (issue2) => {
          if (typeof issue2 === "string") {
            payload.issues.push(issue(issue2, payload.value, ch._zod.def));
          } else {
            const _issue = issue2;
            if (_issue.fatal)
              _issue.continue = false;
            _issue.code ?? (_issue.code = "custom");
            if (!("input" in _issue))
              _issue.input = payload.value;
            _issue.inst ?? (_issue.inst = ch);
            _issue.continue ?? (_issue.continue = !ch._zod.def.abort);
            payload.issues.push(issue(_issue));
          }
        };
        return fn(payload.value, payload);
      }, params);
      return ch;
    }
    // @__NO_SIDE_EFFECTS__
    function _check(fn, params) {
      const ch = new $ZodCheck({
        check: "custom",
        ...normalizeParams(params)
      });
      ch._zod.check = fn;
      return ch;
    }
    function assignProps(target, ...sources) {
      for (const source of sources) {
        for (const key of Reflect.ownKeys(source)) {
          if (Object.prototype.propertyIsEnumerable.call(source, key)) {
            assignProp(target, key, source[key]);
          }
        }
      }
      return target;
    }
    function initializeContext(params) {
      let target = params?.target ?? "draft-2020-12";
      if (target === "draft-4")
        target = "draft-04";
      if (target === "draft-7")
        target = "draft-07";
      return {
        processors: params.processors ?? {},
        metadataRegistry: params?.metadata ?? globalRegistry,
        target,
        unrepresentable: params?.unrepresentable ?? "throw",
        override: params?.override ?? (() => {
        }),
        io: params?.io ?? "output",
        counter: 0,
        seen: /* @__PURE__ */ new Map(),
        sharedDefsExtractedFor: void 0,
        sharedEmitDoneFor: void 0,
        cycles: params?.cycles ?? "ref",
        reused: params?.reused ?? "inline",
        intersections: [],
        deferred: [],
        external: params?.external ?? void 0
      };
    }
    function handleUnrepresentable(schema, ctx, json, params, message) {
      const result2 = typeof ctx.unrepresentable === "function" ? ctx.unrepresentable({ zodSchema: schema, path: params.path, message }) : ctx.unrepresentable;
      if (result2 === "any")
        return false;
      if (result2 === void 0 || result2 === "throw")
        throw new Error(message);
      Object.assign(json, result2);
      return true;
    }
    function processSchema(schema, ctx, _params = { path: [], schemaPath: [] }) {
      var _a3;
      const def = schema._zod.def;
      const seen = ctx.seen.get(schema);
      if (seen) {
        seen.count++;
        const isCycle = _params.schemaPath.includes(schema);
        if (isCycle) {
          seen.cycle = _params.path;
        }
        return seen.schema;
      }
      const result2 = { schema: {}, count: 1, cycle: void 0, path: _params.path };
      ctx.seen.set(schema, result2);
      ctx.sharedDefsExtractedFor = void 0;
      ctx.sharedEmitDoneFor = void 0;
      const overrideSchema = schema._zod.toJSONSchema?.();
      if (overrideSchema) {
        result2.schema = overrideSchema;
      } else {
        const params = {
          ..._params,
          schemaPath: [..._params.schemaPath, schema],
          path: _params.path
        };
        if (schema._zod.processJSONSchema) {
          schema._zod.processJSONSchema(ctx, result2.schema, params);
        } else {
          const _json = result2.schema;
          const processor = ctx.processors[def.type];
          if (!processor) {
            throw new Error(`[toJSONSchema]: Non-representable type encountered: ${def.type}`);
          }
          processor(schema, ctx, _json, params);
        }
        const parent = schema._zod.parent;
        if (parent) {
          if (!result2.ref)
            result2.ref = parent;
          processSchema(parent, ctx, params);
          ctx.seen.get(parent).isParent = true;
        }
      }
      const meta2 = ctx.metadataRegistry.get(schema);
      if (meta2)
        assignProps(result2.schema, meta2);
      if (ctx.io === "input" && isTransforming(schema)) {
        delete result2.schema.examples;
        delete result2.schema.default;
      }
      if (ctx.io === "input" && "_prefault" in result2.schema)
        (_a3 = result2.schema).default ?? (_a3.default = result2.schema._prefault);
      delete result2.schema._prefault;
      const _result = ctx.seen.get(schema);
      return _result.schema;
    }
    function encodeJSONPointerSegment(segment) {
      return segment.replace(/~/g, "~0").replace(/\//g, "~1");
    }
    function extractDefs(ctx, schema) {
      const root = ctx.seen.get(schema);
      if (!root)
        throw new Error("Unprocessed schema. This is a bug in Zod.");
      if (ctx.external && ctx.sharedDefsExtractedFor === ctx.external)
        return;
      const idToSchema = /* @__PURE__ */ new Map();
      for (const entry of ctx.seen.entries()) {
        const id = ctx.metadataRegistry.get(entry[0])?.id;
        if (id) {
          const existing = idToSchema.get(id);
          if (existing && existing !== entry[0]) {
            throw new Error(`Duplicate schema id "${id}" detected during JSON Schema conversion. Two different schemas cannot share the same id when converted together.`);
          }
          idToSchema.set(id, entry[0]);
        }
      }
      const makeURI = (entry) => {
        const defsSegment = ctx.target === "draft-2020-12" ? "$defs" : "definitions";
        if (ctx.external) {
          const externalId = ctx.external.registry.get(entry[0])?.id;
          const uriGenerator = ctx.external.uri ?? ((id2) => id2);
          if (externalId) {
            return { ref: uriGenerator(externalId) };
          }
          const id = entry[1].defId ?? entry[1].schema.id ?? `schema${ctx.counter++}`;
          entry[1].defId = id;
          return { defId: id, ref: `${uriGenerator("__shared")}#/${defsSegment}/${encodeJSONPointerSegment(id)}` };
        }
        const uriPrefix = `#`;
        const defUriPrefix = `${uriPrefix}/${defsSegment}/`;
        if (entry[1] === root && !entry[1].schema.id) {
          return { ref: uriPrefix };
        }
        const defId = entry[1].schema.id ?? `__schema${ctx.counter++}`;
        return { defId, ref: defUriPrefix + encodeJSONPointerSegment(defId) };
      };
      const extractToDef = (entry) => {
        if (entry[1].schema.$ref) {
          return;
        }
        const seen = entry[1];
        const { ref, defId } = makeURI(entry);
        seen.def = { ...seen.schema };
        if (defId)
          seen.defId = defId;
        const schema2 = seen.schema;
        for (const key in schema2) {
          delete schema2[key];
        }
        schema2.$ref = ref;
      };
      if (ctx.cycles === "throw") {
        for (const entry of ctx.seen.entries()) {
          const seen = entry[1];
          if (seen.cycle) {
            throw new Error(`Cycle detected: #/${seen.cycle?.join("/")}/<root>

Set the \`cycles\` parameter to \`"ref"\` to resolve cyclical schemas with defs.`);
          }
        }
      }
      for (const entry of ctx.seen.entries()) {
        const seen = entry[1];
        if (schema === entry[0]) {
          extractToDef(entry);
          continue;
        }
        if (ctx.external) {
          const ext = ctx.external.registry.get(entry[0])?.id;
          if (schema !== entry[0] && ext) {
            extractToDef(entry);
            continue;
          }
        }
        const id = ctx.metadataRegistry.get(entry[0])?.id;
        if (id) {
          extractToDef(entry);
          continue;
        }
        if (seen.cycle) {
          extractToDef(entry);
          continue;
        }
        if (seen.count > 1) {
          if (ctx.reused === "ref") {
            extractToDef(entry);
          }
        }
      }
      if (ctx.external)
        ctx.sharedDefsExtractedFor = ctx.external;
    }
    function compactTypeUnion(schema) {
      const options = schema.anyOf;
      if (!Array.isArray(options) || options.length === 0 || schema.type !== void 0)
        return;
      const types = [];
      for (const option of options) {
        if (!option || typeof option !== "object")
          return;
        compactTypeUnion(option);
        const keys = Object.keys(option);
        if (keys.length !== 1 || keys[0] !== "type")
          return;
        const type = option.type;
        for (const member of Array.isArray(type) ? type : [type]) {
          if (typeof member !== "string")
            return;
          if (!types.includes(member))
            types.push(member);
        }
      }
      delete schema.anyOf;
      schema.type = types.length === 1 ? types[0] : types;
    }
    var FOLDABLE_KEYS = /* @__PURE__ */ new Set(["type", "properties", "required", "additionalProperties"]);
    var UNION_KEYS = ["oneOf", "anyOf"];
    function undeclaredConstraint(member) {
      const extra = member.additionalProperties;
      if (extra === void 0 || extra === false || typeof extra !== "object" || extra === null)
        return null;
      return Object.keys(extra).length ? extra : null;
    }
    function foldObjects(members2) {
      const objects = [];
      for (const member of members2) {
        if (typeof member !== "object" || member.type !== "object")
          return null;
        for (const key in member) {
          if (!FOLDABLE_KEYS.has(key))
            return null;
        }
        objects.push(member);
      }
      const properties = {};
      const required2 = /* @__PURE__ */ new Set();
      for (const object2 of objects) {
        for (const key in object2.properties) {
          if (Object.prototype.hasOwnProperty.call(properties, key))
            continue;
          const parts = [];
          for (const other of objects) {
            const part = other.properties?.[key] ?? undeclaredConstraint(other);
            if (part === null || part === void 0)
              continue;
            if (!parts.some((seen) => JSON.stringify(seen) === JSON.stringify(part)))
              parts.push(part);
          }
          const merged = parts.length === 1 ? parts[0] : foldObjects(parts) ?? { allOf: parts };
          assignProp(properties, key, merged);
        }
        for (const key of object2.required ?? [])
          required2.add(key);
      }
      const folded = { type: "object", properties };
      if (required2.size)
        folded.required = [...required2];
      if (objects.every((object2) => object2.additionalProperties === false)) {
        folded.additionalProperties = false;
      } else {
        const constraints = [];
        for (const object2 of objects) {
          const constraint = undeclaredConstraint(object2);
          if (constraint && !constraints.some((seen) => JSON.stringify(seen) === JSON.stringify(constraint)))
            constraints.push(constraint);
        }
        if (constraints.length === 1)
          folded.additionalProperties = constraints[0];
        else if (constraints.length > 1)
          folded.additionalProperties = { allOf: constraints };
      }
      return folded;
    }
    function foldIntersection(json) {
      const allOf = json.allOf;
      if (!Array.isArray(allOf) || allOf.length < 2)
        return;
      for (const key of FOLDABLE_KEYS)
        if (key in json)
          return;
      const unions = allOf.filter((m) => UNION_KEYS.some((k) => Array.isArray(m[k])));
      let folded = null;
      if (!unions.length) {
        folded = foldObjects(allOf);
      } else {
        const union2 = unions[0];
        const keyword = UNION_KEYS.find((k) => Array.isArray(union2[k]));
        if (Object.keys(union2).length !== 1)
          return;
        const rest = allOf.filter((m) => m !== union2);
        const branches = union2[keyword].map((branch) => foldObjects([...rest, branch]));
        if (branches.some((b) => !b))
          return;
        folded = { [keyword]: branches };
      }
      if (!folded)
        return;
      delete json.allOf;
      assignProps(json, folded);
    }
    function finalize(ctx, schema) {
      const root = ctx.seen.get(schema);
      if (!root)
        throw new Error("Unprocessed schema. This is a bug in Zod.");
      const flattenRef = (zodSchema) => {
        const seen = ctx.seen.get(zodSchema);
        if (seen.ref === null)
          return;
        const schema2 = seen.def ?? seen.schema;
        const _cached = { ...schema2 };
        const ref = seen.ref;
        seen.ref = null;
        if (ref) {
          flattenRef(ref);
          const refSeen = ctx.seen.get(ref);
          const refSchema = refSeen.schema;
          if (refSchema.$ref && (ctx.target === "draft-07" || ctx.target === "draft-04" || ctx.target === "openapi-3.0")) {
            schema2.allOf = schema2.allOf ?? [];
            schema2.allOf.push(refSchema);
          } else {
            assignProps(schema2, refSchema);
          }
          assignProps(schema2, _cached);
          const isParentRef = zodSchema._zod.parent === ref;
          if (isParentRef) {
            for (const key in schema2) {
              if (key === "$ref" || key === "allOf")
                continue;
              if (!(key in _cached)) {
                delete schema2[key];
              }
            }
          }
          if (refSchema.$ref && refSeen.def) {
            for (const key in schema2) {
              if (key === "$ref" || key === "allOf")
                continue;
              if (key in refSeen.def && JSON.stringify(schema2[key]) === JSON.stringify(refSeen.def[key])) {
                delete schema2[key];
              }
            }
          }
        }
        const parent = zodSchema._zod.parent;
        if (parent && parent !== ref) {
          flattenRef(parent);
          const parentSeen = ctx.seen.get(parent);
          if (parentSeen?.schema.$ref) {
            schema2.$ref = parentSeen.schema.$ref;
            if (parentSeen.def) {
              for (const key in schema2) {
                if (key === "$ref" || key === "allOf")
                  continue;
                if (key in parentSeen.def && JSON.stringify(schema2[key]) === JSON.stringify(parentSeen.def[key])) {
                  delete schema2[key];
                }
              }
            }
          }
        }
        ctx.override({
          zodSchema,
          jsonSchema: schema2,
          path: seen.path ?? []
        });
      };
      if (!ctx.external || ctx.sharedEmitDoneFor !== ctx.external) {
        for (const entry of [...ctx.seen.entries()].reverse()) {
          flattenRef(entry[0]);
        }
        if (ctx.target !== "openapi-3.0") {
          for (const entry of ctx.seen.entries()) {
            compactTypeUnion(entry[1].def ?? entry[1].schema);
          }
        }
        for (const rewrite of ctx.deferred)
          rewrite();
        if (ctx.intersections.length) {
          const carriers = /* @__PURE__ */ new Map();
          for (const seen of ctx.seen.values()) {
            for (const json of [seen.schema, seen.def]) {
              const allOf = json?.allOf;
              if (!Array.isArray(allOf))
                continue;
              const existing = carriers.get(allOf);
              if (existing)
                existing.push(json);
              else
                carriers.set(allOf, [json]);
            }
          }
          for (const allOf of ctx.intersections) {
            for (const json of carriers.get(allOf) ?? [])
              foldIntersection(json);
          }
        }
      }
      const result2 = {};
      if (ctx.target === "draft-2020-12") {
        result2.$schema = "https://json-schema.org/draft/2020-12/schema";
      } else if (ctx.target === "draft-07") {
        result2.$schema = "http://json-schema.org/draft-07/schema#";
      } else if (ctx.target === "draft-04") {
        result2.$schema = "http://json-schema.org/draft-04/schema#";
      } else if (ctx.target === "openapi-3.0") {
      } else {
      }
      if (ctx.external?.uri) {
        const id = ctx.external.registry.get(schema)?.id;
        if (!id)
          throw new Error("Schema is missing an `id` property");
        result2.$id = ctx.external.uri(id);
      }
      assignProps(result2, root.defId ? root.schema : root.def ?? root.schema);
      const rootMetaId = ctx.metadataRegistry.get(schema)?.id;
      if (rootMetaId !== void 0 && result2.id === rootMetaId)
        delete result2.id;
      const defs = ctx.external?.defs ?? {};
      if (!ctx.external || ctx.sharedEmitDoneFor !== ctx.external) {
        for (const entry of ctx.seen.entries()) {
          const seen = entry[1];
          if (seen.def && seen.defId) {
            if (seen.def.id === seen.defId)
              delete seen.def.id;
            assignProp(defs, seen.defId, seen.def);
          }
        }
      }
      if (ctx.external)
        ctx.sharedEmitDoneFor = ctx.external;
      if (ctx.external) {
      } else {
        if (Object.keys(defs).length > 0) {
          if (ctx.target === "draft-2020-12") {
            result2.$defs = defs;
          } else {
            result2.definitions = defs;
          }
        }
      }
      try {
        const finalized = JSON.parse(JSON.stringify(result2));
        Object.defineProperty(finalized, "~standard", {
          value: {
            ...schema["~standard"],
            jsonSchema: {
              input: createStandardJSONSchemaMethod(schema, "input", ctx.processors),
              output: createStandardJSONSchemaMethod(schema, "output", ctx.processors)
            }
          },
          enumerable: false,
          writable: false
        });
        return finalized;
      } catch (_err) {
        throw new Error("Error converting schema to JSON.");
      }
    }
    function isTransforming(_schema, _ctx) {
      const ctx = _ctx ?? { seen: /* @__PURE__ */ new Set() };
      if (ctx.seen.has(_schema))
        return false;
      ctx.seen.add(_schema);
      const def = _schema._zod.def;
      if (def.type === "transform")
        return true;
      if (def.type === "array")
        return isTransforming(def.element, ctx);
      if (def.type === "set")
        return isTransforming(def.valueType, ctx);
      if (def.type === "lazy")
        return isTransforming(def.getter(), ctx);
      if (def.type === "promise" || def.type === "optional" || def.type === "nonoptional" || def.type === "nullable" || def.type === "readonly" || def.type === "default" || def.type === "prefault" || def.type === "catch") {
        return isTransforming(def.innerType, ctx);
      }
      if (def.type === "intersection") {
        return isTransforming(def.left, ctx) || isTransforming(def.right, ctx);
      }
      if (def.type === "record" || def.type === "map") {
        return isTransforming(def.keyType, ctx) || isTransforming(def.valueType, ctx);
      }
      if (def.type === "pipe") {
        if (_schema._zod.traits.has("$ZodCodec"))
          return true;
        return isTransforming(def.in, ctx) || isTransforming(def.out, ctx);
      }
      if (def.type === "object") {
        for (const key in def.shape) {
          if (isTransforming(def.shape[key], ctx))
            return true;
        }
        return false;
      }
      if (def.type === "union") {
        for (const option of def.options) {
          if (isTransforming(option, ctx))
            return true;
        }
        return false;
      }
      if (def.type === "tuple") {
        for (const item of def.items) {
          if (isTransforming(item, ctx))
            return true;
        }
        if (def.rest && isTransforming(def.rest, ctx))
          return true;
        return false;
      }
      return false;
    }
    var createToJSONSchemaMethod = (schema, processors = {}) => (params) => {
      const ctx = initializeContext({ ...params, processors });
      processSchema(schema, ctx);
      extractDefs(ctx, schema);
      return finalize(ctx, schema);
    };
    var createStandardJSONSchemaMethod = (schema, io, processors = {}) => (params) => {
      const { libraryOptions, target } = params ?? {};
      const ctx = initializeContext({ ...libraryOptions ?? {}, target, io, processors });
      processSchema(schema, ctx);
      extractDefs(ctx, schema);
      return finalize(ctx, schema);
    };
    var narrowMin = (agg, key, value) => {
      if (agg[key] === void 0 || value > agg[key])
        agg[key] = value;
    };
    var narrowMax = (agg, key, value) => {
      if (agg[key] === void 0 || value < agg[key])
        agg[key] = value;
    };
    var narrowBoth = (agg, value) => {
      narrowMin(agg, "minimum", value);
      narrowMax(agg, "maximum", value);
    };
    var addDivisor = (agg, value) => {
      agg.multipleOf ?? (agg.multipleOf = []);
      if (!agg.multipleOf.includes(value))
        agg.multipleOf.push(value);
    };
    var addPattern = (agg, pattern) => {
      agg.patterns ?? (agg.patterns = /* @__PURE__ */ new Set());
      agg.patterns.add(pattern);
    };
    var intersectMime = (agg, mime) => {
      agg.mime = agg.mime ? agg.mime.filter((m) => mime.includes(m)) : [...mime];
    };
    var setFormat = (agg, format) => {
      agg.format = format;
      if (format.includes("int"))
        agg.isInt = true;
    };
    var minContributor = (agg, def) => narrowMin(agg, "minimum", def.minimum);
    var maxContributor = (agg, def) => narrowMax(agg, "maximum", def.maximum);
    var formatContributor = (ranges) => (agg, def) => {
      setFormat(agg, def.format);
      const [minimum, maximum] = ranges[def.format];
      narrowMin(agg, "minimum", minimum);
      narrowMax(agg, "maximum", maximum);
    };
    var contributors = {
      greater_than: (agg, def) => narrowMin(agg, def.inclusive ? "minimum" : "exclusiveMinimum", def.value),
      less_than: (agg, def) => narrowMax(agg, def.inclusive ? "maximum" : "exclusiveMaximum", def.value),
      multiple_of: (agg, def) => addDivisor(agg, def.value),
      number_format: formatContributor(NUMBER_FORMAT_RANGES),
      bigint_format: formatContributor(BIGINT_FORMAT_RANGES),
      min_length: minContributor,
      max_length: maxContributor,
      length_equals: (agg, def) => narrowBoth(agg, def.length),
      min_size: minContributor,
      max_size: maxContributor,
      size_equals: (agg, def) => narrowBoth(agg, def.size),
      string_format: (agg, def) => {
        setFormat(agg, def.format);
        if (def.pattern)
          addPattern(agg, def.pattern);
        if (def.format === "base64" || def.format === "base64url")
          agg.contentEncoding = def.format;
        if (def.local || def.precision === -1)
          agg.laxFormat = true;
      },
      mime_type: (agg, def) => intersectMime(agg, def.mime)
    };
    function aggregateChecks(schema) {
      const agg = {};
      const def = schema._zod.def;
      const list2 = schema._zod.traits.has("$ZodCheck") ? [schema, ...def.checks ?? []] : def.checks ?? [];
      for (const ch of list2)
        contributors[ch._zod.def.check]?.(agg, ch._zod.def);
      const bag = schema._zod.bag;
      if (bag.minimum !== void 0)
        narrowMin(agg, "minimum", bag.minimum);
      if (bag.exclusiveMinimum !== void 0)
        narrowMin(agg, "exclusiveMinimum", bag.exclusiveMinimum);
      if (bag.maximum !== void 0)
        narrowMax(agg, "maximum", bag.maximum);
      if (bag.exclusiveMaximum !== void 0)
        narrowMax(agg, "exclusiveMaximum", bag.exclusiveMaximum);
      if (bag.multipleOf !== void 0)
        addDivisor(agg, bag.multipleOf);
      if (bag.format !== void 0) {
        agg.format ?? (agg.format = bag.format);
        if (bag.format.includes("int"))
          agg.isInt = true;
      }
      if (bag.mime)
        intersectMime(agg, bag.mime);
      for (const pattern of bag.patterns ?? [])
        addPattern(agg, pattern);
      return agg;
    }
    var formatMap = {
      guid: "uuid",
      url: "uri",
      datetime: "date-time",
      json_string: "json-string",
      regex: ""
      // do not set
    };
    var exactPatterns = /* @__PURE__ */ new Map([
      [base64Charset, base64],
      [base64urlCharset, base64url]
    ]);
    var exactPattern = (p) => exactPatterns.get(p) ?? p;
    var stringProcessor = (schema, ctx, _json, _params) => {
      const json = _json;
      json.type = "string";
      const { minimum, maximum, format, patterns, contentEncoding, laxFormat } = aggregateChecks(schema);
      if (typeof minimum === "number")
        json.minLength = minimum;
      if (typeof maximum === "number")
        json.maxLength = maximum;
      if (format) {
        json.format = formatMap[format] ?? format;
        if (json.format === "")
          delete json.format;
        if (format === "time" || laxFormat) {
          delete json.format;
        }
      }
      if (contentEncoding)
        json.contentEncoding = contentEncoding;
      if (patterns && patterns.size > 0) {
        const patternList = [...patterns].map(exactPattern);
        if (patternList.length === 1)
          json.pattern = patternList[0].source;
        else if (patternList.length > 1) {
          json.allOf = [
            ...patternList.map((regex) => ({
              ...ctx.target === "draft-07" || ctx.target === "draft-04" || ctx.target === "openapi-3.0" ? { type: "string" } : {},
              pattern: regex.source
            }))
          ];
        }
      }
    };
    var numberProcessor = (schema, ctx, _json, params) => {
      const json = _json;
      const { minimum, maximum, multipleOf, exclusiveMaximum, exclusiveMinimum, isInt } = aggregateChecks(schema);
      json.type = isInt ? "integer" : "number";
      const exMin = typeof exclusiveMinimum === "number" && exclusiveMinimum >= (minimum ?? Number.NEGATIVE_INFINITY);
      const exMax = typeof exclusiveMaximum === "number" && exclusiveMaximum <= (maximum ?? Number.POSITIVE_INFINITY);
      const legacy = ctx.target === "draft-04" || ctx.target === "openapi-3.0";
      if (exMin) {
        if (legacy) {
          json.minimum = exclusiveMinimum;
          json.exclusiveMinimum = true;
        } else {
          json.exclusiveMinimum = exclusiveMinimum;
        }
      } else if (typeof minimum === "number") {
        json.minimum = minimum;
      }
      if (exMax) {
        if (legacy) {
          json.maximum = exclusiveMaximum;
          json.exclusiveMaximum = true;
        } else {
          json.exclusiveMaximum = exclusiveMaximum;
        }
      } else if (typeof maximum === "number") {
        json.maximum = maximum;
      }
      if (multipleOf) {
        const divisors = /* @__PURE__ */ new Set();
        for (const divisor of multipleOf) {
          if (Number.isFinite(divisor) && divisor !== 0)
            divisors.add(Math.abs(divisor));
          else
            handleUnrepresentable(schema, ctx, json, params, `A multipleOf divisor of ${divisor} cannot be represented in JSON Schema`);
        }
        const [first, ...rest] = divisors;
        if (first !== void 0)
          json.multipleOf = first;
        if (rest.length)
          json.allOf = [...json.allOf ?? [], ...rest.map((m) => ({ multipleOf: m }))];
      }
    };
    var booleanProcessor = (_schema, _ctx, json, _params) => {
      json.type = "boolean";
    };
    var neverProcessor = (_schema, _ctx, json, _params) => {
      json.not = {};
    };
    var unknownProcessor = (_schema, _ctx, _json, _params) => {
    };
    var enumProcessor = (schema, _ctx, json, _params) => {
      const def = schema._zod.def;
      const values = getEnumValues(def.entries);
      if (values.length === 0) {
        json.not = {};
        return;
      }
      if (values.every((v) => typeof v === "number"))
        json.type = "number";
      if (values.every((v) => typeof v === "string"))
        json.type = "string";
      json.enum = values;
    };
    var customProcessor = (schema, ctx, json, params) => {
      handleUnrepresentable(schema, ctx, json, params, "Custom types cannot be represented in JSON Schema");
    };
    var transformProcessor = (schema, ctx, json, params) => {
      handleUnrepresentable(schema, ctx, json, params, "Transforms cannot be represented in JSON Schema");
    };
    var arrayProcessor = (schema, ctx, _json, params) => {
      const json = _json;
      const def = schema._zod.def;
      const { minimum, maximum } = aggregateChecks(schema);
      if (typeof minimum === "number")
        json.minItems = minimum;
      if (typeof maximum === "number")
        json.maxItems = maximum;
      json.type = "array";
      json.items = processSchema(def.element, ctx, {
        ...params,
        path: [...params.path, "items"]
      });
    };
    function inputOptin(schema) {
      const def = schema._zod.def;
      if (def.type === "pipe" && def.in._zod.traits.has("$ZodTransform")) {
        return inputOptin(def.out);
      }
      if (def.type === "catch") {
        return inputOptin(def.innerType);
      }
      return schema._zod.optin;
    }
    var objectProcessor = (schema, ctx, _json, params) => {
      const json = _json;
      const def = schema._zod.def;
      const shape = def.shape;
      const symbolKeys = Object.getOwnPropertySymbols(shape);
      if (symbolKeys.length && handleUnrepresentable(schema, ctx, json, params, "Symbol keys cannot be represented in JSON Schema")) {
        return;
      }
      json.type = "object";
      json.properties = {};
      for (const key in shape) {
        assignProp(json.properties, key, processSchema(shape[key], ctx, {
          ...params,
          path: [...params.path, "properties", key]
        }));
      }
      const requiredKeys = [];
      for (const key of Object.keys(shape)) {
        const field = def.shape[key];
        if (ctx.io === "input" ? inputOptin(field) === void 0 : field._zod.optout === void 0) {
          requiredKeys.push(key);
        }
      }
      if (requiredKeys.length > 0) {
        json.required = requiredKeys;
      }
      if (def.catchall?._zod.def.type === "never") {
        json.additionalProperties = false;
      } else if (!def.catchall) {
        if (ctx.io === "output")
          json.additionalProperties = false;
      } else if (def.catchall) {
        json.additionalProperties = processSchema(def.catchall, ctx, {
          ...params,
          path: [...params.path, "additionalProperties"]
        });
      }
    };
    var unionProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      const isExclusive = def.inclusive === false;
      const options = def.options.map((x, i) => processSchema(x, ctx, {
        ...params,
        path: [...params.path, isExclusive ? "oneOf" : "anyOf", i]
      }));
      if (isExclusive) {
        json.oneOf = options;
      } else {
        json.anyOf = options;
      }
    };
    var intersectionProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      const a = processSchema(def.left, ctx, {
        ...params,
        path: [...params.path, "allOf", 0]
      });
      const b = processSchema(def.right, ctx, {
        ...params,
        path: [...params.path, "allOf", 1]
      });
      const isSimpleIntersection = (val) => "allOf" in val && Object.keys(val).length === 1;
      const allOf = [
        ...isSimpleIntersection(a) ? a.allOf : [a],
        ...isSimpleIntersection(b) ? b.allOf : [b]
      ];
      json.allOf = allOf;
      ctx.intersections.push(allOf);
    };
    var nullableProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      const inner = processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      if (ctx.target === "openapi-3.0") {
        seen.ref = def.innerType;
        json.nullable = true;
      } else {
        json.anyOf = [inner, { type: "null" }];
      }
    };
    var nonoptionalProcessor = (schema, ctx, _json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
    };
    var UNREPRESENTABLE_DEFAULT = Symbol();
    function serializeDefaultValue(value, schema, ctx, json, params) {
      let unrepresentable = false;
      const serialized = JSON.stringify(value, (_, val) => {
        if (typeof val !== "bigint")
          return val;
        unrepresentable = true;
        return null;
      });
      if (!unrepresentable)
        return JSON.parse(serialized);
      handleUnrepresentable(schema, ctx, json, params, "BigInt defaults cannot be represented in JSON Schema");
      return UNREPRESENTABLE_DEFAULT;
    }
    var defaultProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
      const value = serializeDefaultValue(def.defaultValue, schema, ctx, json, params);
      if (value !== UNREPRESENTABLE_DEFAULT)
        json.default = value;
    };
    var prefaultProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
      if (ctx.io !== "input")
        return;
      const value = serializeDefaultValue(def.defaultValue, schema, ctx, json, params);
      if (value !== UNREPRESENTABLE_DEFAULT)
        json._prefault = value;
    };
    var catchProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
      let catchValue;
      try {
        catchValue = def.catchValue(void 0);
      } catch {
        handleUnrepresentable(schema, ctx, json, params, "Dynamic catch values are not supported in JSON Schema");
        return;
      }
      json.default = catchValue;
    };
    var pipeProcessor = (schema, ctx, _json, params) => {
      const def = schema._zod.def;
      const inIsTransform = def.in._zod.traits.has("$ZodTransform");
      const innerType = ctx.io === "input" ? inIsTransform ? def.out : def.in : def.out;
      processSchema(innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = innerType;
    };
    var readonlyProcessor = (schema, ctx, json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
      json.readOnly = true;
    };
    var optionalProcessor = (schema, ctx, _json, params) => {
      const def = schema._zod.def;
      processSchema(def.innerType, ctx, params);
      const seen = ctx.seen.get(schema);
      seen.ref = def.innerType;
    };
    var _installedErrorProtos = /* @__PURE__ */ new WeakSet([Object.prototype, Error.prototype]);
    function _lazyMethod(proto, key, make) {
      Object.defineProperty(proto, key, {
        configurable: true,
        enumerable: false,
        get() {
          const value = make(this);
          Object.defineProperty(this, key, { value, configurable: true, writable: true });
          return value;
        },
        set(value) {
          Object.defineProperty(this, key, { value, configurable: true, writable: true });
        }
      });
    }
    var initializer2 = (inst, issues) => {
      $ZodError.init(inst, issues);
      inst.name = "ZodError";
      const proto = Object.getPrototypeOf(inst);
      if (_installedErrorProtos.has(proto))
        return;
      _installedErrorProtos.add(proto);
      _lazyMethod(proto, "format", (self) => (mapper) => formatError(self, mapper));
      _lazyMethod(proto, "flatten", (self) => (mapper) => flattenError(self, mapper));
      _lazyMethod(proto, "addIssue", (self) => (issue2) => {
        self.issues.push(issue2);
        self.message = JSON.stringify(self.issues, jsonStringifyReplacer, 2);
      });
      _lazyMethod(proto, "addIssues", (self) => (issues2) => {
        self.issues.push(...issues2);
        self.message = JSON.stringify(self.issues, jsonStringifyReplacer, 2);
      });
      Object.defineProperty(proto, "isEmpty", {
        configurable: true,
        enumerable: false,
        get() {
          return this.issues.length === 0;
        }
      });
    };
    var ZodRealError = /* @__PURE__ */ $constructor("ZodError", initializer2, void 0, {
      Parent: Error
    });
    var parse = /* @__PURE__ */ _parse(ZodRealError);
    var parseAsync = /* @__PURE__ */ _parseAsync(ZodRealError);
    var safeParse = /* @__PURE__ */ _safeParse(ZodRealError);
    var safeParseAsync = /* @__PURE__ */ _safeParseAsync(ZodRealError);
    var encode = /* @__PURE__ */ _encode(ZodRealError);
    var decode = /* @__PURE__ */ _decode(ZodRealError);
    var encodeAsync = /* @__PURE__ */ _encodeAsync(ZodRealError);
    var decodeAsync = /* @__PURE__ */ _decodeAsync(ZodRealError);
    var safeEncode = /* @__PURE__ */ _safeEncode(ZodRealError);
    var safeDecode = /* @__PURE__ */ _safeDecode(ZodRealError);
    var safeEncodeAsync = /* @__PURE__ */ _safeEncodeAsync(ZodRealError);
    var safeDecodeAsync = /* @__PURE__ */ _safeDecodeAsync(ZodRealError);
    function _ensureDefaultLocale() {
      if (!globalConfig.localeError)
        config(en_default());
    }
    function _ensureDefaultMemoizer() {
      if (!globalConfig.memoizer)
        config({ memoizer: memoizer() });
    }
    var ZodType = /* @__PURE__ */ $constructor("ZodType", (inst, def) => {
      _ensureDefaultLocale();
      $ZodType.init(inst, def);
      inst.def = def;
      inst.type = def.type;
      return inst;
    }, {
      check(...chks) {
        const def = this.def;
        return this.clone(util_exports.mergeDefs(def, {
          checks: [
            ...def.checks ?? [],
            ...chks.map((ch) => typeof ch === "function" ? { _zod: { check: ch, def: { check: "custom" }, onattach: [] } } : ch)
          ]
        }), { parent: true });
      },
      with(...chks) {
        return this.check(...chks);
      },
      clone(def, params) {
        return clone(this, def, params);
      },
      brand() {
        return this;
      },
      register(reg, meta2) {
        reg.add(this, meta2);
        return this;
      },
      refine(check, params) {
        return this.check(refine(check, params));
      },
      superRefine(refinement, params) {
        return this.check(superRefine(refinement, params));
      },
      overwrite(fn) {
        return this.check(/* @__PURE__ */ _overwrite(fn));
      },
      optional() {
        return optional(this);
      },
      exactOptional() {
        return exactOptional(this);
      },
      nullable() {
        return nullable(this);
      },
      nullish() {
        return optional(nullable(this));
      },
      nonoptional(params) {
        return nonoptional(this, params);
      },
      array() {
        return array(this);
      },
      or(arg) {
        return union([this, arg]);
      },
      and(arg) {
        return intersection(this, arg);
      },
      transform(tx) {
        return pipe(this, transform(tx));
      },
      default(d) {
        return _default(this, d);
      },
      prefault(d) {
        return prefault(this, d);
      },
      catch(params) {
        return _catch(this, params);
      },
      pipe(target) {
        return pipe(this, target);
      },
      readonly() {
        return readonly(this);
      },
      describe(description) {
        const cl = this.clone();
        globalRegistry.add(cl, { description });
        return cl;
      },
      meta(...args) {
        if (args.length === 0)
          return globalRegistry.get(this);
        const cl = this.clone();
        globalRegistry.add(cl, args[0]);
        return cl;
      },
      isOptional() {
        return this.safeParse(void 0).success;
      },
      isNullable() {
        return this.safeParse(null).success;
      },
      apply(fn, ...args) {
        return args.length === 0 ? fn(this) : fn(this, ...args);
      },
      // Overrides core's `~standard` to add `jsonSchema`. Must stay a prototype entry: redefining it per instance demotes instances to dictionary mode.
      get "~standard"() {
        return util_exports.hide(this, "~standard", {
          ...standardProps(this),
          jsonSchema: {
            input: createStandardJSONSchemaMethod(this, "input"),
            output: createStandardJSONSchemaMethod(this, "output")
          }
        });
      },
      set "~standard"(value) {
        util_exports.own(this, "~standard", value);
      },
      parse: function _parse2(data, params) {
        return parse(this, data, params, { callee: _parse2 });
      },
      parseAsync: async function _parseAsync2(data, params) {
        return await parseAsync(this, data, params, { callee: _parseAsync2 });
      },
      safeParse(data, params) {
        return safeParse(this, data, params);
      },
      async safeParseAsync(data, params) {
        return safeParseAsync(this, data, params);
      },
      // `spa` is an alias: same function object as `safeParseAsync`, as before.
      get spa() {
        return this?.safeParseAsync;
      },
      set spa(value) {
        util_exports.own(this, "spa", value);
      },
      validate(data, params) {
        return validate(this, data, params);
      },
      validateAsync(data, params) {
        return validateAsync(this, data, params);
      },
      encode: function _encode2(data, params) {
        return encode(this, data, params, { callee: _encode2 });
      },
      decode: function _decode2(data, params) {
        return decode(this, data, params, { callee: _decode2 });
      },
      encodeAsync: async function _encodeAsync2(data, params) {
        return await encodeAsync(this, data, params, { callee: _encodeAsync2 });
      },
      decodeAsync: async function _decodeAsync2(data, params) {
        return await decodeAsync(this, data, params, { callee: _decodeAsync2 });
      },
      safeEncode(data, params) {
        return safeEncode(this, data, params);
      },
      safeDecode(data, params) {
        return safeDecode(this, data, params);
      },
      async safeEncodeAsync(data, params) {
        return safeEncodeAsync(this, data, params);
      },
      async safeDecodeAsync(data, params) {
        return safeDecodeAsync(this, data, params);
      },
      toJSONSchema(params) {
        return createToJSONSchemaMethod(this, {})(params);
      },
      // Reads through to the registry on every access, so it must not cache.
      get description() {
        return globalRegistry.get(this)?.description;
      },
      // No setter: `schema._def = x` throws, as it did when `_def` was a non-writable own property.
      get _def() {
        return this._zod.def;
      }
    });
    var _ZodString = /* @__PURE__ */ $constructor(
      "_ZodString",
      (inst, def) => {
        $ZodString.init(inst, def);
        ZodType.init(inst, def);
        inst._zod.processJSONSchema = (ctx, json, params) => stringProcessor(inst, ctx, json, params);
      },
      /* @__PURE__ */ util_exports.derived({
        format: (inst) => aggregateChecks(inst).format ?? null,
        minLength: (inst) => aggregateChecks(inst).minimum ?? null,
        maxLength: (inst) => aggregateChecks(inst).maximum ?? null
      }, {
        regex(...args) {
          return this.check(/* @__PURE__ */ _regex(...args));
        },
        includes(...args) {
          return this.check(/* @__PURE__ */ _includes(...args));
        },
        startsWith(...args) {
          return this.check(/* @__PURE__ */ _startsWith(...args));
        },
        endsWith(...args) {
          return this.check(/* @__PURE__ */ _endsWith(...args));
        },
        min(...args) {
          return this.check(/* @__PURE__ */ _minLength(...args));
        },
        max(...args) {
          return this.check(/* @__PURE__ */ _maxLength(...args));
        },
        length(...args) {
          return this.check(/* @__PURE__ */ _length(...args));
        },
        nonempty(...args) {
          return this.check(/* @__PURE__ */ _minLength(1, ...args));
        },
        lowercase(params) {
          return this.check(/* @__PURE__ */ _lowercase(params));
        },
        uppercase(params) {
          return this.check(/* @__PURE__ */ _uppercase(params));
        },
        trim() {
          return this.check(/* @__PURE__ */ _trim());
        },
        normalize(...args) {
          return this.check(/* @__PURE__ */ _normalize(...args));
        },
        toLowerCase() {
          return this.check(/* @__PURE__ */ _toLowerCase());
        },
        toUpperCase() {
          return this.check(/* @__PURE__ */ _toUpperCase());
        },
        slugify() {
          return this.check(/* @__PURE__ */ _slugify());
        }
      })
    );
    var ZodString = /* @__PURE__ */ $constructor("ZodString", (inst, def) => {
      $ZodString.init(inst, def);
      _ZodString.init(inst, def);
    }, {
      email(params) {
        return this.check(/* @__PURE__ */ _email(ZodEmail, params));
      },
      url(params) {
        return this.check(/* @__PURE__ */ _url(ZodURL, params));
      },
      jwt(params) {
        return this.check(/* @__PURE__ */ _jwt(ZodJWT, params));
      },
      emoji(params) {
        return this.check(/* @__PURE__ */ _emoji2(ZodEmoji, params));
      },
      guid(params) {
        return this.check(/* @__PURE__ */ _guid(ZodGUID, params));
      },
      uuid(params) {
        return this.check(/* @__PURE__ */ _uuid(ZodUUID, params));
      },
      uuidv4(params) {
        return this.check(/* @__PURE__ */ _uuidv4(ZodUUID, params));
      },
      uuidv6(params) {
        return this.check(/* @__PURE__ */ _uuidv6(ZodUUID, params));
      },
      uuidv7(params) {
        return this.check(/* @__PURE__ */ _uuidv7(ZodUUID, params));
      },
      nanoid(params) {
        return this.check(/* @__PURE__ */ _nanoid(ZodNanoID, params));
      },
      cuid(params) {
        return this.check(/* @__PURE__ */ _cuid(ZodCUID, params));
      },
      cuid2(params) {
        return this.check(/* @__PURE__ */ _cuid2(ZodCUID2, params));
      },
      ulid(params) {
        return this.check(/* @__PURE__ */ _ulid(ZodULID, params));
      },
      base64(params) {
        return this.check(/* @__PURE__ */ _base64(ZodBase64, params));
      },
      base64url(params) {
        return this.check(/* @__PURE__ */ _base64url(ZodBase64URL, params));
      },
      xid(params) {
        return this.check(/* @__PURE__ */ _xid(ZodXID, params));
      },
      ksuid(params) {
        return this.check(/* @__PURE__ */ _ksuid(ZodKSUID, params));
      },
      ipv4(params) {
        return this.check(/* @__PURE__ */ _ipv4(ZodIPv4, params));
      },
      ipv6(params) {
        return this.check(/* @__PURE__ */ _ipv6(ZodIPv6, params));
      },
      cidrv4(params) {
        return this.check(/* @__PURE__ */ _cidrv4(ZodCIDRv4, params));
      },
      cidrv6(params) {
        return this.check(/* @__PURE__ */ _cidrv6(ZodCIDRv6, params));
      },
      e164(params) {
        return this.check(/* @__PURE__ */ _e164(ZodE164, params));
      },
      datetime(params) {
        return this.check(/* @__PURE__ */ _isoDateTime(ZodISODateTime, params));
      },
      date(params) {
        return this.check(/* @__PURE__ */ _isoDate(ZodISODate, params));
      },
      time(params) {
        return this.check(/* @__PURE__ */ _isoTime(ZodISOTime, params));
      },
      duration(params) {
        return this.check(/* @__PURE__ */ _isoDuration(ZodISODuration, params));
      }
    });
    function string2(params) {
      return /* @__PURE__ */ _string(ZodString, params);
    }
    var ZodStringFormat = /* @__PURE__ */ $constructor("ZodStringFormat", (inst, def) => {
      $ZodStringFormat.init(inst, def);
      _ZodString.init(inst, def);
    });
    var ZodISODateTime = /* @__PURE__ */ $constructor("ZodISODateTime", (inst, def) => {
      $ZodISODateTime.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodISODate = /* @__PURE__ */ $constructor("ZodISODate", (inst, def) => {
      $ZodISODate.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodISOTime = /* @__PURE__ */ $constructor("ZodISOTime", (inst, def) => {
      $ZodISOTime.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodISODuration = /* @__PURE__ */ $constructor("ZodISODuration", (inst, def) => {
      $ZodISODuration.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodEmail = /* @__PURE__ */ $constructor("ZodEmail", (inst, def) => {
      $ZodEmail.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodGUID = /* @__PURE__ */ $constructor("ZodGUID", (inst, def) => {
      $ZodGUID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodUUID = /* @__PURE__ */ $constructor("ZodUUID", (inst, def) => {
      $ZodUUID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodURL = /* @__PURE__ */ $constructor("ZodURL", (inst, def) => {
      $ZodURL.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodEmoji = /* @__PURE__ */ $constructor("ZodEmoji", (inst, def) => {
      $ZodEmoji.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodNanoID = /* @__PURE__ */ $constructor("ZodNanoID", (inst, def) => {
      $ZodNanoID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodCUID = /* @__PURE__ */ $constructor("ZodCUID", (inst, def) => {
      $ZodCUID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodCUID2 = /* @__PURE__ */ $constructor("ZodCUID2", (inst, def) => {
      $ZodCUID2.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodULID = /* @__PURE__ */ $constructor("ZodULID", (inst, def) => {
      $ZodULID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodXID = /* @__PURE__ */ $constructor("ZodXID", (inst, def) => {
      $ZodXID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodKSUID = /* @__PURE__ */ $constructor("ZodKSUID", (inst, def) => {
      $ZodKSUID.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodIPv4 = /* @__PURE__ */ $constructor("ZodIPv4", (inst, def) => {
      $ZodIPv4.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodIPv6 = /* @__PURE__ */ $constructor("ZodIPv6", (inst, def) => {
      $ZodIPv6.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodCIDRv4 = /* @__PURE__ */ $constructor("ZodCIDRv4", (inst, def) => {
      $ZodCIDRv4.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodCIDRv6 = /* @__PURE__ */ $constructor("ZodCIDRv6", (inst, def) => {
      $ZodCIDRv6.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodBase64 = /* @__PURE__ */ $constructor("ZodBase64", (inst, def) => {
      $ZodBase64.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodBase64URL = /* @__PURE__ */ $constructor("ZodBase64URL", (inst, def) => {
      $ZodBase64URL.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodE164 = /* @__PURE__ */ $constructor("ZodE164", (inst, def) => {
      $ZodE164.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodJWT = /* @__PURE__ */ $constructor("ZodJWT", (inst, def) => {
      $ZodJWT.init(inst, def);
      ZodStringFormat.init(inst, def);
    });
    var ZodNumber = /* @__PURE__ */ $constructor(
      "ZodNumber",
      (inst, def) => {
        $ZodNumber.init(inst, def);
        ZodType.init(inst, def);
        inst._zod.processJSONSchema = (ctx, json, params) => numberProcessor(inst, ctx, json, params);
        inst.isFinite = true;
      },
      /* @__PURE__ */ util_exports.derived({
        minValue: (inst) => {
          const { minimum, exclusiveMinimum } = aggregateChecks(inst);
          return Math.max(minimum ?? Number.NEGATIVE_INFINITY, exclusiveMinimum ?? Number.NEGATIVE_INFINITY);
        },
        maxValue: (inst) => {
          const { maximum, exclusiveMaximum } = aggregateChecks(inst);
          return Math.min(maximum ?? Number.POSITIVE_INFINITY, exclusiveMaximum ?? Number.POSITIVE_INFINITY);
        },
        isInt: (inst) => {
          const { isInt, multipleOf } = aggregateChecks(inst);
          return !!isInt || !!multipleOf?.some(Number.isSafeInteger);
        },
        format: (inst) => aggregateChecks(inst).format ?? null
      }, {
        gt(value, params) {
          return this.check(/* @__PURE__ */ _gt(value, params));
        },
        gte(value, params) {
          return this.check(/* @__PURE__ */ _gte(value, params));
        },
        min(value, params) {
          return this.check(/* @__PURE__ */ _gte(value, params));
        },
        lt(value, params) {
          return this.check(/* @__PURE__ */ _lt(value, params));
        },
        lte(value, params) {
          return this.check(/* @__PURE__ */ _lte(value, params));
        },
        max(value, params) {
          return this.check(/* @__PURE__ */ _lte(value, params));
        },
        int(params) {
          return this.check(int(params));
        },
        safe(params) {
          return this.check(int(params));
        },
        positive(params) {
          return this.check(/* @__PURE__ */ _gt(0, params));
        },
        nonnegative(params) {
          return this.check(/* @__PURE__ */ _gte(0, params));
        },
        negative(params) {
          return this.check(/* @__PURE__ */ _lt(0, params));
        },
        nonpositive(params) {
          return this.check(/* @__PURE__ */ _lte(0, params));
        },
        multipleOf(value, params) {
          return this.check(/* @__PURE__ */ _multipleOf(value, params));
        },
        step(value, params) {
          return this.check(/* @__PURE__ */ _multipleOf(value, params));
        },
        finite() {
          return this;
        }
      })
    );
    function number2(params) {
      return /* @__PURE__ */ _number(ZodNumber, params);
    }
    var ZodNumberFormat = /* @__PURE__ */ $constructor("ZodNumberFormat", (inst, def) => {
      $ZodNumberFormat.init(inst, def);
      ZodNumber.init(inst, def);
    });
    function int(params) {
      return /* @__PURE__ */ _int(ZodNumberFormat, params);
    }
    var ZodBoolean = /* @__PURE__ */ $constructor("ZodBoolean", (inst, def) => {
      $ZodBoolean.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => booleanProcessor(inst, ctx, json, params);
    });
    function boolean2(params) {
      return /* @__PURE__ */ _boolean(ZodBoolean, params);
    }
    var ZodUnknown = /* @__PURE__ */ $constructor("ZodUnknown", (inst, def) => {
      $ZodUnknown.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => unknownProcessor(inst, ctx, json, params);
    });
    function unknown() {
      return /* @__PURE__ */ _unknown(ZodUnknown);
    }
    var ZodNever = /* @__PURE__ */ $constructor("ZodNever", (inst, def) => {
      $ZodNever.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => neverProcessor(inst, ctx, json, params);
    });
    function never(params) {
      return /* @__PURE__ */ _never(ZodNever, params);
    }
    var ZodArray = /* @__PURE__ */ $constructor("ZodArray", (inst, def) => {
      _ensureDefaultMemoizer();
      $ZodArray.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => arrayProcessor(inst, ctx, json, params);
      inst.element = def.element;
    }, {
      min(n, params) {
        return this.check(/* @__PURE__ */ _minLength(n, params));
      },
      nonempty(params) {
        return this.check(/* @__PURE__ */ _minLength(1, params));
      },
      max(n, params) {
        return this.check(/* @__PURE__ */ _maxLength(n, params));
      },
      length(n, params) {
        return this.check(/* @__PURE__ */ _length(n, params));
      },
      unwrap() {
        return this.element;
      }
    });
    function array(element, params) {
      return /* @__PURE__ */ _array(ZodArray, element, params);
    }
    var ZodObject = /* @__PURE__ */ $constructor("ZodObject", (inst, def) => {
      _ensureDefaultMemoizer();
      $ZodObjectJIT.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => objectProcessor(inst, ctx, json, params);
      util_exports.installLazyProp(inst, "shape", (self) => self._zod.def.shape, false);
    }, {
      keyof() {
        return _enum(Object.keys(this._zod.def.shape));
      },
      catchall(catchall) {
        return this.clone(util_exports.mergeDefs(this._zod.def, { catchall }));
      },
      passthrough() {
        return this.clone(util_exports.mergeDefs(this._zod.def, { catchall: unknown() }));
      },
      loose() {
        return this.clone(util_exports.mergeDefs(this._zod.def, { catchall: unknown() }));
      },
      strict() {
        return this.clone(util_exports.mergeDefs(this._zod.def, { catchall: never() }));
      },
      strip() {
        return this.clone(util_exports.mergeDefs(this._zod.def, { catchall: void 0 }));
      },
      extend(incoming) {
        return util_exports.extend(this, incoming);
      },
      safeExtend(incoming) {
        return util_exports.safeExtend(this, incoming);
      },
      merge(other) {
        return util_exports.merge(this, other);
      },
      pick(mask) {
        return util_exports.pick(this, mask);
      },
      omit(mask) {
        return util_exports.omit(this, mask);
      },
      partial(...args) {
        return util_exports.partial(ZodOptional, this, args[0]);
      },
      exactPartial(...args) {
        return util_exports.partial(ZodExactOptional, this, args[0], "exactPartial");
      },
      required(...args) {
        return util_exports.required(ZodNonOptional, this, args[0]);
      }
    });
    function object(shape, params) {
      const def = {
        type: "object",
        shape: shape ?? {},
        ...util_exports.normalizeParams(params)
      };
      return new ZodObject(def);
    }
    var ZodUnion = /* @__PURE__ */ $constructor("ZodUnion", (inst, def) => {
      $ZodUnion.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => unionProcessor(inst, ctx, json, params);
      inst.options = def.options;
    });
    function union(options, params) {
      return new ZodUnion({
        type: "union",
        options,
        ...util_exports.normalizeParams(params)
      });
    }
    var ZodIntersection = /* @__PURE__ */ $constructor("ZodIntersection", (inst, def) => {
      $ZodIntersection.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => intersectionProcessor(inst, ctx, json, params);
    });
    function intersection(left, right) {
      return new ZodIntersection({
        type: "intersection",
        left,
        right
      });
    }
    var ZodEnum = /* @__PURE__ */ $constructor("ZodEnum", (inst, def) => {
      $ZodEnum.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => enumProcessor(inst, ctx, json, params);
      inst.enum = def.entries;
      inst.options = [...inst._zod.values];
      const keys = new Set(Object.keys(def.entries));
      inst.extract = (values, params) => {
        const newEntries = {};
        for (const value of values) {
          if (keys.has(value)) {
            newEntries[value] = def.entries[value];
          } else
            throw new Error(`Key ${value} not found in enum`);
        }
        return new ZodEnum({
          ...def,
          checks: [],
          ...util_exports.normalizeParams(params),
          entries: newEntries
        });
      };
      inst.exclude = (values, params) => {
        const newEntries = { ...def.entries };
        for (const value of values) {
          if (keys.has(value)) {
            delete newEntries[value];
          } else
            throw new Error(`Key ${value} not found in enum`);
        }
        return new ZodEnum({
          ...def,
          checks: [],
          ...util_exports.normalizeParams(params),
          entries: newEntries
        });
      };
    });
    function _enum(values, params) {
      const entries = Array.isArray(values) ? Object.fromEntries(values.map((v) => [v, v])) : values;
      return new ZodEnum({
        type: "enum",
        entries,
        ...util_exports.normalizeParams(params)
      });
    }
    var ZodTransform = /* @__PURE__ */ $constructor("ZodTransform", (inst, def) => {
      _ensureDefaultMemoizer();
      $ZodTransform.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => transformProcessor(inst, ctx, json, params);
      inst._zod.parse = (payload, _ctx) => {
        if (_ctx.direction === "backward") {
          throw new $ZodEncodeError(inst.constructor.name);
        }
        payload.addIssue = (issue2) => {
          if (typeof issue2 === "string") {
            payload.issues.push(util_exports.issue(issue2, payload.value, def));
          } else {
            const _issue = issue2;
            if (_issue.fatal)
              _issue.continue = false;
            _issue.code ?? (_issue.code = "custom");
            if (!("input" in _issue))
              _issue.input = payload.value;
            _issue.inst ?? (_issue.inst = inst);
            payload.issues.push(util_exports.issue(_issue));
          }
        };
        const output2 = def.transform(payload.value, payload);
        if (output2 instanceof Promise) {
          return output2.then((output22) => {
            payload.value = output22;
            return payload;
          });
        }
        payload.value = output2;
        return payload;
      };
    });
    function transform(fn) {
      return new ZodTransform({
        type: "transform",
        transform: fn
      });
    }
    var ZodOptional = /* @__PURE__ */ $constructor("ZodOptional", (inst, def) => {
      $ZodOptional.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => optionalProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function optional(innerType) {
      return new ZodOptional({
        type: "optional",
        innerType
      });
    }
    var ZodExactOptional = /* @__PURE__ */ $constructor("ZodExactOptional", (inst, def) => {
      $ZodExactOptional.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => optionalProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function exactOptional(innerType) {
      return new ZodExactOptional({
        type: "optional",
        innerType
      });
    }
    var ZodNullable = /* @__PURE__ */ $constructor("ZodNullable", (inst, def) => {
      $ZodNullable.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => nullableProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function nullable(innerType) {
      return new ZodNullable({
        type: "nullable",
        innerType
      });
    }
    var ZodDefault = /* @__PURE__ */ $constructor("ZodDefault", (inst, def) => {
      $ZodDefault.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => defaultProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
      inst.removeDefault = inst.unwrap;
    });
    function _default(innerType, defaultValue) {
      return new ZodDefault({
        type: "default",
        innerType,
        get defaultValue() {
          return typeof defaultValue === "function" ? defaultValue() : util_exports.shallowClone(defaultValue);
        }
      });
    }
    var ZodPrefault = /* @__PURE__ */ $constructor("ZodPrefault", (inst, def) => {
      $ZodPrefault.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => prefaultProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function prefault(innerType, defaultValue) {
      return new ZodPrefault({
        type: "prefault",
        innerType,
        get defaultValue() {
          return typeof defaultValue === "function" ? defaultValue() : util_exports.shallowClone(defaultValue);
        }
      });
    }
    var ZodNonOptional = /* @__PURE__ */ $constructor("ZodNonOptional", (inst, def) => {
      $ZodNonOptional.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => nonoptionalProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function nonoptional(innerType, params) {
      return new ZodNonOptional({
        type: "nonoptional",
        innerType,
        ...util_exports.normalizeParams(params)
      });
    }
    var ZodCatch = /* @__PURE__ */ $constructor("ZodCatch", (inst, def) => {
      $ZodCatch.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => catchProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
      inst.removeCatch = inst.unwrap;
    });
    function _catch(innerType, catchValue) {
      return new ZodCatch({
        type: "catch",
        innerType,
        catchValue: typeof catchValue === "function" ? catchValue : util_exports.constantCatch(catchValue)
      });
    }
    var ZodPipe = /* @__PURE__ */ $constructor("ZodPipe", (inst, def) => {
      $ZodPipe.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => pipeProcessor(inst, ctx, json, params);
      inst.in = def.in;
      inst.out = def.out;
    });
    function pipe(in_, out) {
      return new ZodPipe({
        type: "pipe",
        in: in_,
        out
        // ...util.normalizeParams(params),
      });
    }
    var ZodReadonly = /* @__PURE__ */ $constructor("ZodReadonly", (inst, def) => {
      $ZodReadonly.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => readonlyProcessor(inst, ctx, json, params);
      inst.unwrap = () => inst._zod.def.innerType;
    });
    function readonly(innerType) {
      return new ZodReadonly({
        type: "readonly",
        innerType
      });
    }
    var ZodCustom = /* @__PURE__ */ $constructor("ZodCustom", (inst, def) => {
      $ZodCustom.init(inst, def);
      ZodType.init(inst, def);
      inst._zod.processJSONSchema = (ctx, json, params) => customProcessor(inst, ctx, json, params);
    });
    function refine(fn, _params = {}) {
      return /* @__PURE__ */ _refine(ZodCustom, fn, _params);
    }
    function superRefine(fn, params) {
      return /* @__PURE__ */ _superRefine(fn, params);
    }
    var z = { array, boolean: boolean2, enum: _enum, number: number2, object, string: string2, union, unknown };
    var contractVersion = 1;
    var ciAssessmentCapability2 = "ci-review-assessment/v1";
    var deadlineVerdictCapability2 = "deadline-review-verdict/v1";
    var deterministicVerdictCapability2 = "deterministic-review-verdict/v1";
    var designDimensions = ["requirements", "content", "visual", "production", "approval"];
    var designStatuses = ["PASS", "FAIL", "NEEDS_HUMAN", "NOT_CHECKED"];
    var conclusions = ["\u901A\u8FC7", "\u6709\u6761\u4EF6\u901A\u8FC7", "\u4E0D\u901A\u8FC7", "\u5BA1\u67E5\u672A\u5B8C\u6210"];
    var technicalProfile = "technical";
    var designScoreRule = { profiles: ["design", "mixed"], requiredScore: "N/A" };
    var scoreRuleDescription = `${technicalProfile}: N/A or a 0-10 score with at most one decimal; numeric values remain compatible; ${designScoreRule.profiles.join(" and ")}: ${designScoreRule.requiredScore} only; numeric code scores are invalid.`;
    var conclusionPasses = /* @__PURE__ */ new Map([
      ["\u901A\u8FC7", true],
      ["\u6709\u6761\u4EF6\u901A\u8FC7", true],
      ["\u4E0D\u901A\u8FC7", false],
      ["\u5BA1\u67E5\u672A\u5B8C\u6210", false]
    ]);
    var messages = {
      RESULT_ROOT_INVALID: "root must be an object",
      SCHEMA_VERSION_UNSUPPORTED: "schema_version must be 1.0 or 1.1",
      CONCLUSION_UNSUPPORTED: "conclusion is not supported",
      SHOULD_PASS_INVALID: "should_pass must be boolean",
      CONCLUSION_SHOULD_PASS_MISMATCH: "conclusion and should_pass are inconsistent",
      SCORE_INVALID: "score must be N/A or a 0.0-10.0 /10 value",
      INCOMPLETE_SCORE_INVALID: "incomplete review must use score N/A",
      TEXT_REQUIRED: "must be a non-empty string",
      TEXT_ARRAY_INVALID: "red_lines and suggestions must be arrays",
      TEXT_ARRAY_ENTRY_INVALID: "entries must be non-empty strings",
      REJECTION_REQUIRES_RED_LINES: "a rejected review requires red_lines",
      RED_LINES_FORBID_PASS: "red_lines require should_pass=false",
      INCOMPLETE_REASONS_INVALID: "incomplete_reasons must be an array of non-empty strings",
      INCOMPLETE_REASONS_REQUIRE_INCOMPLETE: "incomplete_reasons require conclusion=\u5BA1\u67E5\u672A\u5B8C\u6210",
      REVIEW_PROFILE_UNSUPPORTED: "review_profile is unsupported",
      TECHNICAL_DESIGN_REVIEW_FORBIDDEN: "technical profile cannot hide design_review",
      DESIGN_SCHEMA_VERSION_INVALID: "design profile requires schema 1.1",
      DESIGN_SCORE_INVALID: `${designScoreRule.profiles.join("/")} profiles require score ${designScoreRule.requiredScore}, not a code score`,
      DESIGN_REVIEW_REQUIRED: "design_review and dimensions are required",
      DESIGN_STAGE_UNSUPPORTED: "design stage is unsupported",
      DESIGN_DIMENSION_UNKNOWN: "unknown design dimension",
      DESIGN_DIMENSION_INVALID: "invalid design dimension",
      DESIGN_EVIDENCE_INVALID: "design_review dimensions evidence is invalid",
      DESIGN_EVIDENCE_TOO_MANY: "design_review dimensions evidence contains too many entries",
      DESIGN_FINDINGS_INVALID: "design findings must be a bounded array",
      DESIGN_FINDING_INVALID: "invalid design finding",
      DESIGN_STATUS_REQUIRES_EVIDENCE: "design status needs evidence",
      REQUIRED_DESIGN_FAILURE_FORBIDS_PASS: "required failed design dimension cannot pass",
      REQUIRED_DESIGN_CHECK_INCOMPLETE: "required unchecked design dimension requires incomplete conclusion",
      P0_DESIGN_FINDING_MUST_BLOCK: "P0 cannot be nonblocking",
      BLOCKING_DESIGN_FINDING_REQUIRES_REJECTION: "blocking finding requires rejection and red_lines",
      MIXED_TECHNICAL_APPENDIX_REQUIRED: "mixed profile requires relevant technical_appendix",
      DESIGN_TECHNICAL_APPENDIX_FORBIDDEN: "design profile cannot hide a technical appendix",
      INCOMPLETE_DESIGN_REASONS_REQUIRED: "incomplete design review requires specific reasons",
      CI_ASSESSMENT_REQUIRED: "ci_assessment is required when CI assessment is enabled",
      CI_ASSESSMENT_INVALID: "ci_assessment is invalid",
      CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED: "a complete CI assessment requires reviewed_scope",
      CI_ASSESSMENT_COMPLETION_MISMATCH: "CI assessment completion and conclusion are inconsistent",
      CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED: "an incomplete CI assessment requires incomplete_reasons",
      CI_ASSESSMENT_BLOCKING_CHECK: "a blocking remaining check cannot be reported as review complete or passing",
      CI_ASSESSMENT_CONDITIONAL_REQUIRED: "a passing review with remaining checks must use \u6709\u6761\u4EF6\u901A\u8FC7",
      DEADLINE_PARTIAL_SCORE_REQUIRED: "a partial conditional pass must use score N/A",
      DEADLINE_PARTIAL_CHECKS_REQUIRED: "a partial conditional pass must disclose its remaining checks",
      DETERMINISTIC_PARTIAL_SCORE_REQUIRED: "a partial deterministic verdict must use score N/A",
      DETERMINISTIC_PARTIAL_CHECKS_REQUIRED: "a partial deterministic verdict must disclose its remaining checks",
      DETERMINISTIC_NONBLOCKING_INCOMPLETE: "a reviewed non-blocking gap must use a partial conditional verdict",
      DETERMINISTIC_BLOCKER_PROOF_REQUIRED: "a deterministic blocking check requires complete impact and clearance evidence"
    };
    var contractCodes = new Set(Object.keys(messages));
    function nonEmptyString(schema, description, maxLength, errorCode = "TEXT_REQUIRED") {
      let value = schema.string().min(1, { message: errorCode }).regex(/[^\s\u0085]/u, { message: errorCode });
      if (maxLength !== void 0) {
        value = value.max(maxLength).refine((text) => text.length <= maxLength, { message: errorCode });
      }
      return value.describe(description);
    }
    function validationOptionsFrom(options = {}) {
      if (!options || typeof options !== "object" || Array.isArray(options)) {
        throw new TypeError("validation options must be an object");
      }
      if (options.ciAssessmentEnabled !== void 0 && typeof options.ciAssessmentEnabled !== "boolean") {
        throw new TypeError("ciAssessmentEnabled must be an explicit boolean");
      }
      if (options.deadlineVerdictEnabled !== void 0 && typeof options.deadlineVerdictEnabled !== "boolean") {
        throw new TypeError("deadlineVerdictEnabled must be an explicit boolean");
      }
      if (options.deterministicVerdictEnabled !== void 0 && typeof options.deterministicVerdictEnabled !== "boolean") {
        throw new TypeError("deterministicVerdictEnabled must be an explicit boolean");
      }
      const ciAssessmentEnabled2 = options.ciAssessmentEnabled === true;
      const deadlineVerdictEnabled2 = options.deadlineVerdictEnabled === true;
      const deterministicVerdictEnabled2 = options.deterministicVerdictEnabled === true;
      if (deadlineVerdictEnabled2 && !ciAssessmentEnabled2) {
        throw new TypeError("deadlineVerdictEnabled requires ciAssessmentEnabled=true");
      }
      if (deterministicVerdictEnabled2 && !ciAssessmentEnabled2) {
        throw new TypeError("deterministicVerdictEnabled requires ciAssessmentEnabled=true");
      }
      return { ciAssessmentEnabled: ciAssessmentEnabled2, deadlineVerdictEnabled: deadlineVerdictEnabled2, deterministicVerdictEnabled: deterministicVerdictEnabled2 };
    }
    function ciAssessmentSchema(schema, options = {}) {
      const { deadlineVerdictEnabled: deadlineVerdictEnabled2 = false, deterministicVerdictEnabled: deterministicVerdictEnabled2 = false } = options;
      const reviewedScope = nonEmptyString(schema, "A concrete source, behavior, or review area covered by this CI review.", 500, "CI_ASSESSMENT_INVALID");
      const blockerProof = deterministicVerdictEnabled2 ? {
        changed_path: nonEmptyString(schema, "A path changed in the fixed current diff that creates this unresolved risk.", 500, "CI_ASSESSMENT_INVALID").optional(),
        unresolved_question: nonEmptyString(schema, "The specific correctness or security question about the changed behavior.", 1e3, "CI_ASSESSMENT_INVALID").optional(),
        required_by: nonEmptyString(schema, "The concrete requirement or review gate and its trusted source.", 1e3, "CI_ASSESSMENT_INVALID").optional(),
        fixed_evidence: nonEmptyString(schema, "Fixed evidence identity and the observed facts that connect the changed path to the risk.", 2e3, "CI_ASSESSMENT_INVALID").optional(),
        clearance_condition: nonEmptyString(schema, "The specific fixed evidence and outcome that would clear this check.", 1e3, "CI_ASSESSMENT_INVALID").optional(),
        stage: schema.enum(["source_semantics", "current_security", "l3_release", "product_baseline"]).describe("Review stage for this blocking gap.").optional()
      } : {};
      const remainingCheck = schema.object({
        description: nonEmptyString(schema, "For a blocking check, state the pending verification and concrete clearance condition; otherwise state the remaining check, up to 1000 UTF-16 code units.", 1e3, "CI_ASSESSMENT_INVALID"),
        blocking: schema.boolean().describe("Whether this remaining check prevents a passing review."),
        basis: nonEmptyString(schema, "For a blocking check, explain why the work is required; otherwise explain why it is non-blocking or out of scope, up to 2000 UTF-16 code units.", 2e3, "CI_ASSESSMENT_INVALID"),
        ...blockerProof
      }).strict().describe("A bounded remaining review check with its blocking status and justification.");
      return schema.object({
        required_review_complete: schema.boolean().describe("Whether all necessary review work for the trusted scope is complete." + (deadlineVerdictEnabled2 || deterministicVerdictEnabled2 ? " Keep false when coverage is incomplete, including a partial conditional result." : "")),
        reviewed_scope: schema.array(reviewedScope).max(100).describe("At most 100 concrete reviewed source, behavior, or review areas." + (deadlineVerdictEnabled2 || deterministicVerdictEnabled2 ? " A partial conditional result requires at least one area actually reviewed." : "")),
        remaining_checks: schema.array(remainingCheck).max(50).describe("At most 50 remaining checks; a passing result may contain only justified non-blocking checks." + (deadlineVerdictEnabled2 ? " A deadline partial result must list every unreviewed scope as non-blocking and include at least one item." : "") + (deterministicVerdictEnabled2 ? " A partial conditional result is available at any review stage; blocking items require all structured impact and clearance fields." : ""))
      }).strict().describe("CI-only review completion assessment." + (deadlineVerdictEnabled2 ? " Deadline partial passes retain incomplete_reasons, use score N/A, and require no red_lines or blocking checks." : "") + (deterministicVerdictEnabled2 ? " Partial conditional passes retain incomplete_reasons, use score N/A, and require no red_lines or blocking checks." : ""));
    }
    function designDimension(schema) {
      return schema.object({
        status: schema.enum(designStatuses).describe("Observed status of this design dimension."),
        required: schema.boolean().describe("Whether this dimension is required in the current review stage."),
        summary: nonEmptyString(schema, "A concise design-dimension summary, up to 16000 UTF-16 code units.", 16e3, "DESIGN_DIMENSION_INVALID"),
        evidence: schema.array(nonEmptyString(schema, "Located evidence, up to 16000 UTF-16 code units.", 16e3, "DESIGN_EVIDENCE_INVALID")).max(30).describe("At most 30 non-empty evidence strings.")
      }).passthrough().describe("A single design review dimension.");
    }
    function designFinding(schema) {
      return schema.object({
        dimension: schema.enum(designDimensions).describe("Design dimension this finding belongs to."),
        path: nonEmptyString(schema, "Affected file or artifact path, up to 16000 UTF-16 code units.", 16e3, "DESIGN_FINDING_INVALID"),
        location: nonEmptyString(schema, "Precise page, section, or source location.", 16e3, "DESIGN_FINDING_INVALID"),
        actual: nonEmptyString(schema, "What the reviewed artifact currently contains.", 16e3, "DESIGN_FINDING_INVALID"),
        expected: nonEmptyString(schema, "The requirement or expected state.", 16e3, "DESIGN_FINDING_INVALID"),
        source: nonEmptyString(schema, "Source for the requirement or expected state.", 16e3, "DESIGN_FINDING_INVALID"),
        severity: schema.enum(["P0", "P1", "P2", "P3"]).describe("Finding severity."),
        blocking: schema.boolean().describe("Whether this finding prevents a passing conclusion."),
        impact: nonEmptyString(schema, "Why this finding matters.", 16e3, "DESIGN_FINDING_INVALID"),
        fix: nonEmptyString(schema, "Concrete correction or next action.", 16e3, "DESIGN_FINDING_INVALID"),
        human_action: nonEmptyString(schema, "Human decision or action still required.", 16e3, "DESIGN_FINDING_INVALID")
      }).passthrough().describe("A located, actionable design finding.");
    }
    function designReview(schema) {
      const dimensions = Object.fromEntries(designDimensions.map((key) => [key, designDimension(schema)]));
      return schema.object({
        stage: schema.enum(["concept", "design-review", "prepress-handoff"]).describe("Design review stage."),
        dimensions: schema.object(dimensions).strict().describe("The five required design review dimensions."),
        findings: schema.array(designFinding(schema)).max(100).describe("At most 100 structured design findings."),
        technical_appendix: schema.string().max(16e3).refine((text) => text.length <= 16e3, { message: "maximum length exceeded" }).optional().describe("Required for mixed reviews; prohibited for pure design reviews.")
      }).passthrough().describe("Structured design review details.");
    }
    function createToolArgs(schema, options = {}) {
      if (!schema || typeof schema.object !== "function" || typeof schema.string !== "function") {
        throw new TypeError("createToolArgs requires the SDK Zod namespace");
      }
      const { ciAssessmentEnabled: ciAssessmentEnabled2, deadlineVerdictEnabled: deadlineVerdictEnabled2, deterministicVerdictEnabled: deterministicVerdictEnabled2 } = validationOptionsFrom(options);
      const args = {
        schema_version: schema.enum(["1.0", "1.1"]).describe("Result schema version. New submissions use 1.1; 1.0 remains readable for rolling upgrades."),
        conclusion: schema.enum(conclusions).describe("Final review conclusion."),
        score: schema.union([
          schema.number().min(0).max(10).multipleOf(0.1).refine((value) => Number.isFinite(value) && Number.isInteger(value * 10)),
          schema.string().regex(/^(?:[0-9](?:\.[0-9])?|10(?:\.0)?)\/10$|^N\/A$/)
        ]).describe(`Score rules by review_profile: ${scoreRuleDescription}` + (deadlineVerdictEnabled2 || deterministicVerdictEnabled2 ? " A partial conditional CI pass must use N/A, not an estimated full-review score." : "")),
        should_pass: schema.boolean().describe("True for \u901A\u8FC7 or \u6709\u6761\u4EF6\u901A\u8FC7; false for \u4E0D\u901A\u8FC7 or \u5BA1\u67E5\u672A\u5B8C\u6210." + (deadlineVerdictEnabled2 ? " An incomplete CI assessment may conditionally pass only under the deadline verdict rules." : "") + (deterministicVerdictEnabled2 ? " An evidence-based partial conditional result is available before or after the review cutoff." : "")),
        scope: nonEmptyString(schema, "Files, revisions, and scope covered by this review."),
        documentation: nonEmptyString(schema, "Documentation and policy findings."),
        quality: nonEmptyString(schema, "Implementation quality and risk findings."),
        tdd_assessment: schema.unknown().optional().describe("Optional non-gating TDD observation; invalid values degrade to UNVERIFIED during rendering."),
        e2e: nonEmptyString(schema, "End-to-end consistency and validation findings."),
        red_lines: schema.array(nonEmptyString(schema, "A non-empty blocking finding.", void 0, "TEXT_ARRAY_ENTRY_INVALID")).describe("Confirmed blocking findings; a non-empty list forces should_pass=false." + (deadlineVerdictEnabled2 || deterministicVerdictEnabled2 ? " Include confirmed findings only; assess uncertain candidates through non-blocking disclosures or a proven blocking remaining check." : "")),
        incomplete_reasons: schema.array(nonEmptyString(schema, "A specific incomplete-review reason.", void 0, "INCOMPLETE_REASONS_INVALID")).optional().describe("Specific reasons the review is incomplete." + (deadlineVerdictEnabled2 ? " A deadline conditional pass retains these coverage gaps." : "") + (deterministicVerdictEnabled2 ? " A partial conditional pass retains these coverage gaps at any review stage." : "")),
        suggestions: schema.array(nonEmptyString(schema, "A non-empty non-blocking suggestion.", void 0, "TEXT_ARRAY_ENTRY_INVALID")).describe("Non-blocking suggestions."),
        review_profile: schema.enum([technicalProfile, ...designScoreRule.profiles]).optional().describe(`Review profile; omitted means ${technicalProfile}. ${scoreRuleDescription}`),
        design_review: designReview(schema).nullable().optional().describe("Required for design and mixed profiles. Only technical null is normalized to omission.")
      };
      if (ciAssessmentEnabled2) args.ci_assessment = ciAssessmentSchema(schema, { deadlineVerdictEnabled: deadlineVerdictEnabled2, deterministicVerdictEnabled: deterministicVerdictEnabled2 });
      return args;
    }
    function addIssue(ctx, code, field) {
      const path = field === "$" ? [] : field.split(".");
      ctx.addIssue({ code: "custom", path, message: code });
    }
    function crossFieldRules(result2, ctx, options = {}) {
      if (!conclusionPasses.has(result2.conclusion) || typeof result2.should_pass !== "boolean" || !Array.isArray(result2.red_lines)) {
        return;
      }
      if (result2.should_pass !== conclusionPasses.get(result2.conclusion)) {
        addIssue(ctx, "CONCLUSION_SHOULD_PASS_MISMATCH", "should_pass");
      }
      const normalizedScore2 = typeof result2.score === "number" ? `${result2.score}/10` : result2.score;
      if (result2.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" && normalizedScore2 !== "N/A") {
        addIssue(ctx, "INCOMPLETE_SCORE_INVALID", "score");
      }
      if (result2.conclusion === "\u4E0D\u901A\u8FC7" && result2.red_lines.length === 0) {
        addIssue(ctx, "REJECTION_REQUIRES_RED_LINES", "red_lines");
      }
      if (result2.red_lines.length > 0 && result2.should_pass) {
        addIssue(ctx, "RED_LINES_FORBID_PASS", "red_lines");
      }
      const incompleteReasons2 = Array.isArray(result2.incomplete_reasons) ? result2.incomplete_reasons : [];
      const deterministicVerdictEnabled2 = options.deterministicVerdictEnabled === true;
      const partialConditionalVerdict = (options.deadlineVerdictEnabled === true || deterministicVerdictEnabled2) && result2.ci_assessment?.required_review_complete === false && result2.conclusion === "\u6709\u6761\u4EF6\u901A\u8FC7" && result2.should_pass === true;
      const partialRedLineRejection = deterministicVerdictEnabled2 && result2.ci_assessment?.required_review_complete === false && result2.conclusion === "\u4E0D\u901A\u8FC7" && result2.should_pass === false && result2.red_lines.length > 0;
      if (incompleteReasons2.length > 0 && result2.conclusion !== "\u5BA1\u67E5\u672A\u5B8C\u6210" && !partialConditionalVerdict && !partialRedLineRejection) {
        addIssue(ctx, "INCOMPLETE_REASONS_REQUIRE_INCOMPLETE", "incomplete_reasons");
      }
      if (options.ciAssessmentEnabled === true && result2.ci_assessment && typeof result2.ci_assessment === "object") {
        const assessment = result2.ci_assessment;
        const reviewIncomplete = result2.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210";
        if ((assessment.required_review_complete || partialConditionalVerdict) && assessment.reviewed_scope.length === 0) {
          addIssue(ctx, "CI_ASSESSMENT_REVIEWED_SCOPE_REQUIRED", "ci_assessment.reviewed_scope");
        }
        const partialReviewVerdict = partialConditionalVerdict || partialRedLineRejection;
        if (!partialReviewVerdict && assessment.required_review_complete === reviewIncomplete) {
          addIssue(ctx, "CI_ASSESSMENT_COMPLETION_MISMATCH", "ci_assessment.required_review_complete");
        }
        if (!assessment.required_review_complete && incompleteReasons2.length === 0) {
          addIssue(ctx, "CI_ASSESSMENT_INCOMPLETE_REASONS_REQUIRED", "incomplete_reasons");
        }
        if (assessment.remaining_checks.some((check) => check.blocking) && (assessment.required_review_complete || result2.should_pass)) {
          addIssue(ctx, "CI_ASSESSMENT_BLOCKING_CHECK", "ci_assessment.remaining_checks");
        }
        if (deterministicVerdictEnabled2 && assessment.remaining_checks.some((check) => check.blocking && ["changed_path", "unresolved_question", "required_by", "fixed_evidence", "clearance_condition", "stage"].some((field) => typeof check[field] !== "string" || !check[field].trim()))) {
          addIssue(ctx, "DETERMINISTIC_BLOCKER_PROOF_REQUIRED", "ci_assessment.remaining_checks");
        }
        if (result2.conclusion === "\u901A\u8FC7" && assessment.remaining_checks.length > 0) {
          addIssue(ctx, "CI_ASSESSMENT_CONDITIONAL_REQUIRED", "ci_assessment.remaining_checks");
        }
        if (partialConditionalVerdict && normalizedScore2 !== "N/A") {
          addIssue(ctx, deterministicVerdictEnabled2 ? "DETERMINISTIC_PARTIAL_SCORE_REQUIRED" : "DEADLINE_PARTIAL_SCORE_REQUIRED", "score");
        }
        if (partialConditionalVerdict && assessment.remaining_checks.length === 0) {
          addIssue(ctx, deterministicVerdictEnabled2 ? "DETERMINISTIC_PARTIAL_CHECKS_REQUIRED" : "DEADLINE_PARTIAL_CHECKS_REQUIRED", "ci_assessment.remaining_checks");
        }
        if (partialRedLineRejection && normalizedScore2 !== "N/A") {
          addIssue(ctx, "DETERMINISTIC_PARTIAL_SCORE_REQUIRED", "score");
        }
        if (deterministicVerdictEnabled2 && !assessment.required_review_complete && assessment.reviewed_scope.length > 0 && result2.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" && !assessment.remaining_checks.some((check) => check.blocking) && result2.red_lines.length === 0) {
          addIssue(ctx, "DETERMINISTIC_NONBLOCKING_INCOMPLETE", "conclusion");
        }
      }
      const profile = result2.review_profile === void 0 ? "technical" : result2.review_profile;
      if (!["technical", "design", "mixed"].includes(profile)) return;
      if (profile === "technical") {
        if (result2.design_review !== void 0) {
          addIssue(ctx, "TECHNICAL_DESIGN_REVIEW_FORBIDDEN", "design_review");
        }
        return;
      }
      if (result2.schema_version !== "1.1") {
        addIssue(ctx, "DESIGN_SCHEMA_VERSION_INVALID", "schema_version");
        return;
      }
      if (designScoreRule.profiles.includes(profile) && result2.score !== designScoreRule.requiredScore) {
        addIssue(ctx, "DESIGN_SCORE_INVALID", "score");
        return;
      }
      if (result2.design_review === void 0 || result2.design_review === null) {
        addIssue(ctx, "DESIGN_REVIEW_REQUIRED", "design_review");
        return;
      }
      const report = result2.design_review;
      if (!report || typeof report !== "object" || Array.isArray(report) || !report.dimensions || typeof report.dimensions !== "object" || Array.isArray(report.dimensions) || !Array.isArray(report.findings)) return;
      for (const key of designDimensions) {
        const item = report.dimensions[key];
        if (!item || typeof item !== "object" || Array.isArray(item) || !Array.isArray(item.evidence)) return;
        if (["PASS", "FAIL"].includes(item.status) && item.evidence.length === 0) {
          addIssue(ctx, "DESIGN_STATUS_REQUIRES_EVIDENCE", `design_review.dimensions.${key}.evidence`);
        }
        if (item.required && item.status === "FAIL" && result2.should_pass) {
          addIssue(ctx, "REQUIRED_DESIGN_FAILURE_FORBIDS_PASS", `design_review.dimensions.${key}.status`);
        }
        if (item.required && ["NOT_CHECKED", "NEEDS_HUMAN"].includes(item.status) && result2.conclusion !== "\u5BA1\u67E5\u672A\u5B8C\u6210" && !partialConditionalVerdict && !partialRedLineRejection) {
          addIssue(ctx, "REQUIRED_DESIGN_CHECK_INCOMPLETE", `design_review.dimensions.${key}.status`);
        }
      }
      report.findings.forEach((finding, index) => {
        if (!finding || typeof finding !== "object" || Array.isArray(finding)) return;
        if (finding.severity === "P0" && !finding.blocking) {
          addIssue(ctx, "P0_DESIGN_FINDING_MUST_BLOCK", `design_review.findings.${index}.blocking`);
        }
        if (finding.blocking && (result2.should_pass || result2.red_lines.length === 0)) {
          addIssue(ctx, "BLOCKING_DESIGN_FINDING_REQUIRES_REJECTION", `design_review.findings.${index}.blocking`);
        }
      });
      if (profile === "mixed" && (typeof report.technical_appendix !== "string" || !report.technical_appendix.trim() || report.technical_appendix.length > 16e3)) {
        addIssue(ctx, "MIXED_TECHNICAL_APPENDIX_REQUIRED", "design_review.technical_appendix");
      }
      if (profile === "design" && report.technical_appendix !== void 0) {
        addIssue(ctx, "DESIGN_TECHNICAL_APPENDIX_FORBIDDEN", "design_review.technical_appendix");
      }
      if (result2.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" && incompleteReasons2.length === 0) {
        addIssue(ctx, "INCOMPLETE_DESIGN_REASONS_REQUIRED", "incomplete_reasons");
      }
    }
    function createResultSchema(schema, options = {}) {
      const validationOptions = validationOptionsFrom(options);
      return schema.object(createToolArgs(schema, options)).superRefine((result2, ctx) => crossFieldRules(result2, ctx, validationOptions));
    }
    var standaloneResultSchema = createResultSchema(z);
    var standaloneCiAssessmentResultSchema = createResultSchema(z, { ciAssessmentEnabled: true });
    var standaloneDeadlineVerdictResultSchema = createResultSchema(z, {
      ciAssessmentEnabled: true,
      deadlineVerdictEnabled: true
    });
    var standaloneDeterministicVerdictResultSchema = createResultSchema(z, {
      ciAssessmentEnabled: true,
      deterministicVerdictEnabled: true
    });
    var topLevelFields = /* @__PURE__ */ new Set([
      "schema_version",
      "conclusion",
      "score",
      "should_pass",
      "scope",
      "documentation",
      "quality",
      "tdd_assessment",
      "e2e",
      "red_lines",
      "incomplete_reasons",
      "suggestions",
      "review_profile",
      "design_review",
      "ci_assessment"
    ]);
    var findingFieldsAllowed = /* @__PURE__ */ new Set([
      "dimension",
      "path",
      "location",
      "actual",
      "expected",
      "source",
      "severity",
      "blocking",
      "impact",
      "fix",
      "human_action"
    ]);
    function isArrayIndex(segment) {
      return typeof segment === "string" && /^(?:0|[1-9][0-9]{0,2})$/.test(segment);
    }
    function safeFieldPath(path) {
      if (path.length === 0) return "$";
      const parts = path.map(String);
      if (!topLevelFields.has(parts[0])) return "$";
      if (parts[0] === "ci_assessment") {
        if (parts.length === 1) return "ci_assessment";
        if (["required_review_complete", "reviewed_scope", "remaining_checks"].includes(parts[1])) {
          return `ci_assessment.${parts[1]}`;
        }
        return "ci_assessment";
      }
      if (parts[0] !== "design_review") return parts[0];
      if (parts.length === 1) return "design_review";
      if (parts[1] === "stage" || parts[1] === "technical_appendix") return `design_review.${parts[1]}`;
      if (parts[1] === "dimensions") {
        if (parts.length === 2) return "design_review.dimensions";
        if (!designDimensions.includes(parts[2])) return "design_review.dimensions";
        if (parts.length === 3) return `design_review.dimensions.${parts[2]}`;
        if (parts[3] === "status" || parts[3] === "required" || parts[3] === "summary" || parts[3] === "evidence") {
          return `design_review.dimensions.${parts[2]}.${parts[3]}`;
        }
        return `design_review.dimensions.${parts[2]}`;
      }
      if (parts[1] === "findings") {
        if (parts.length === 2) return "design_review.findings";
        if (!isArrayIndex(parts[2])) return "design_review.findings";
        if (parts.length === 3) return `design_review.findings.${parts[2]}`;
        if (findingFieldsAllowed.has(parts[3])) return `design_review.findings.${parts[2]}.${parts[3]}`;
        return `design_review.findings.${parts[2]}`;
      }
      return "design_review";
    }
    function errorForIssue(issue2, input2) {
      const field = safeFieldPath(issue2.path);
      if (contractCodes.has(issue2.message)) return { code: issue2.message, field };
      if (field === "ci_assessment") {
        return {
          code: input2.ci_assessment === void 0 ? "CI_ASSESSMENT_REQUIRED" : "CI_ASSESSMENT_INVALID",
          field
        };
      }
      if (field.startsWith("ci_assessment.")) return { code: "CI_ASSESSMENT_INVALID", field };
      if (field === "schema_version") return { code: "SCHEMA_VERSION_UNSUPPORTED", field };
      if (field === "conclusion") return { code: "CONCLUSION_UNSUPPORTED", field };
      if (field === "score") return { code: "SCORE_INVALID", field };
      if (field === "should_pass") return { code: "SHOULD_PASS_INVALID", field };
      if (field === "red_lines" || field === "suggestions") {
        const code = issue2.path.length > 1 ? "TEXT_ARRAY_ENTRY_INVALID" : "TEXT_ARRAY_INVALID";
        return { code, field };
      }
      if (field === "incomplete_reasons") return { code: "INCOMPLETE_REASONS_INVALID", field };
      if (field === "review_profile") return { code: "REVIEW_PROFILE_UNSUPPORTED", field };
      if (field === "design_review.stage") return { code: "DESIGN_STAGE_UNSUPPORTED", field };
      if (field === "design_review.dimensions") {
        const code = issue2.code === "unrecognized_keys" ? "DESIGN_DIMENSION_UNKNOWN" : "DESIGN_REVIEW_REQUIRED";
        return { code, field };
      }
      if (field.startsWith("design_review.dimensions.")) {
        const parts = field.split(".");
        const dimension = parts[2];
        if (parts[3] === "evidence") {
          const code = issue2.code === "too_big" && issue2.maximum === 30 ? "DESIGN_EVIDENCE_TOO_MANY" : "DESIGN_EVIDENCE_INVALID";
          return { code, field };
        }
        return { code: "DESIGN_DIMENSION_INVALID", field: `design_review.dimensions.${dimension}` };
      }
      if (field === "design_review.findings" || field.startsWith("design_review.findings.")) {
        const code = issue2.code === "too_big" || issue2.code === "invalid_type" && field === "design_review.findings" ? "DESIGN_FINDINGS_INVALID" : "DESIGN_FINDING_INVALID";
        return { code, field: field === "design_review.findings" ? field : field.split(".").slice(0, 3).join(".") };
      }
      if (field === "design_review.technical_appendix") {
        const code = input2.review_profile === "design" ? "DESIGN_TECHNICAL_APPENDIX_FORBIDDEN" : "MIXED_TECHNICAL_APPENDIX_REQUIRED";
        return { code, field };
      }
      if (field === "design_review") return { code: "DESIGN_REVIEW_REQUIRED", field };
      if (["scope", "documentation", "quality", "e2e"].includes(field)) return { code: "TEXT_REQUIRED", field };
      return { code: "RESULT_FIELD_INVALID", field };
    }
    function normalizeAndValidateResult2(input2, options = {}) {
      const validationOptions = validationOptionsFrom(options);
      if (!input2 || typeof input2 !== "object" || Array.isArray(input2)) {
        return { ok: false, error: { code: "RESULT_ROOT_INVALID", field: "$" } };
      }
      let candidate = input2;
      const profile = input2.review_profile === void 0 ? "technical" : input2.review_profile;
      if (profile === "technical" && input2.design_review === null) {
        candidate = { ...input2 };
        delete candidate.design_review;
      }
      const schema = validationOptions.deadlineVerdictEnabled ? validationOptions.deterministicVerdictEnabled ? standaloneDeterministicVerdictResultSchema : standaloneDeadlineVerdictResultSchema : validationOptions.deterministicVerdictEnabled ? standaloneDeterministicVerdictResultSchema : validationOptions.ciAssessmentEnabled ? standaloneCiAssessmentResultSchema : standaloneResultSchema;
      const parsed = schema.safeParse(candidate);
      if (!parsed.success) {
        const issue2 = parsed.error.issues[0];
        return { ok: false, error: errorForIssue(issue2, candidate) };
      }
      return { ok: true, result: candidate };
    }
  }
});

// design_review_report.js
var require_design_review_report = __commonJS({
  "design_review_report.js"(exports2, module2) {
    "use strict";
    var dimensions = [
      ["requirements", "\u8BBE\u8BA1\u8303\u56F4\u4E0E\u9700\u6C42"],
      ["content", "\u5185\u5BB9\u3001\u53CC\u8BED\u4E0E\u54C1\u724C"],
      ["visual", "\u7248\u5F0F\u4E0E\u89C6\u89C9"],
      ["production", "\u6E90\u6587\u4EF6\u3001\u5BFC\u51FA\u4E0E\u5370\u524D"],
      ["approval", "\u7248\u672C\u5BA1\u6279\u4E0E\u7ED3\u8BBA"]
    ];
    function renderDesign2(result2, report, section, ciAssessmentSummary2 = []) {
      const escapeDisclosureTags = (value) => value.replace(
        /<\/?(?:details|summary)\b[^>]*>/gi,
        (tag) => tag.replace(/</g, "&lt;").replace(/>/g, "&gt;")
      );
      const safeSection2 = (value) => escapeDisclosureTags(section(value));
      const list2 = (values) => values.length ? values.map((value, index) => `${index + 1}. ${safeSection2(value)}`).join("\n") : "\u65E0";
      const stageNames = { concept: "\u6982\u5FF5\u8BA8\u8BBA", "design-review": "\u8BBE\u8BA1\u8BC4\u5BA1", "prepress-handoff": "\u5370\u524D\u4EA4\u4ED8" };
      const statusNames = { PASS: "\u5DF2\u6838\u5BF9", FAIL: "\u9700\u8981\u4FEE\u6539", NEEDS_HUMAN: "\u8FD8\u9700\u786E\u8BA4", NOT_CHECKED: "\u5C1A\u672A\u6838\u5BF9" };
      const conclusionNames = {
        "\u901A\u8FC7": "\u672C\u9636\u6BB5\u5DF2\u68C0\u67E5\u7684\u5185\u5BB9\u7B26\u5408\u8981\u6C42\u3002",
        "\u6709\u6761\u4EF6\u901A\u8FC7": "\u672C\u9636\u6BB5\u53EF\u4EE5\u7EE7\u7EED\u63A8\u8FDB\uFF0C\u8BF7\u4E00\u5E76\u5904\u7406\u4E0B\u65B9\u5EFA\u8BAE\u3002",
        "\u4E0D\u901A\u8FC7": "\u8BF7\u5148\u4FEE\u6539\u4E0B\u65B9\u5FC5\u987B\u6539\u7684\u95EE\u9898\uFF0C\u518D\u7EE7\u7EED\u672C\u9636\u6BB5\u4EA4\u4ED8\u3002",
        "\u5BA1\u67E5\u672A\u5B8C\u6210": "\u76EE\u524D\u8FD8\u4E0D\u80FD\u7ED9\u51FA\u5B8C\u6574\u7ED3\u8BBA\uFF0C\u8BF7\u5148\u8865\u9F50\u4E0B\u65B9\u6750\u6599\u6216\u786E\u8BA4\u3002"
      };
      const ciAssessmentEnabled2 = ciAssessmentSummary2.length > 0;
      const reviewStatus2 = ciAssessmentEnabled2 && result2.ci_assessment?.required_review_complete === false ? result2.should_pass ? "partial" : "incomplete" : result2.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" ? "incomplete" : "complete";
      const body2 = [
        `**\u672C\u6B21\u7ED3\u8BBA\uFF1A${conclusionNames[result2.conclusion]}**`,
        `\u672C\u6B21\u8BC4\u5BA1\u5904\u4E8E\u300C${stageNames[report.stage]}\u300D\u9636\u6BB5\u3002`,
        "\u672C\u7ED3\u8BBA\u4EC5\u8986\u76D6\u672C\u9636\u6BB5\u8BBE\u8BA1\u5BA1\u67E5\uFF1B\u5370\u5237\u3001\u91CF\u4EA7\u6216\u53D1\u9001\u4F9B\u5E94\u5546\u4ECD\u9700\u5BF9\u5E94\u7248\u672C\u7684\u6388\u6743\u3002",
        ""
      ];
      if (result2.red_lines.length) body2.push("**\u8FD9\u6B21\u5148\u5904\u7406\u8FD9\u4E9B\u95EE\u9898**", list2(result2.red_lines), "");
      if (ciAssessmentSummary2.length) body2.push(...ciAssessmentSummary2.map(escapeDisclosureTags), "");
      for (const [index, [key, title]] of dimensions.entries()) {
        const item = report.dimensions[key];
        body2.push(
          `### ${index + 1}. ${title}`,
          `**${statusNames[item.status]}${item.required ? "" : "\uFF08\u672C\u9636\u6BB5\u975E\u5FC5\u9700\uFF0C\u89C1\u8BF4\u660E\uFF09"}**`,
          safeSection2(item.summary)
        );
        for (const finding of report.findings.filter((f) => f.dimension === key)) {
          const action = finding.blocking ? "\u5FC5\u987B\u6539" : item.status === "NEEDS_HUMAN" ? "\u8FD8\u9700\u786E\u8BA4" : finding.severity === "P3" ? "\u5EFA\u8BAE" : "\u9700\u4FEE\u6539";
          body2.push(
            `#### ${action}\uFF1A${safeSection2(finding.path)} \xB7 ${safeSection2(finding.location)}`,
            `- **\u770B\u5230\u7684\u95EE\u9898**\uFF1A${safeSection2(finding.actual)}`,
            `- **\u4E3A\u4EC0\u4E48\u8981\u5904\u7406**\uFF1A${safeSection2(finding.impact)}`,
            `- **\u600E\u4E48\u6539**\uFF1A${safeSection2(finding.fix)}`,
            `- **\u7531\u8C01\u5224\u65AD\u4EC0\u4E48**\uFF1A${safeSection2(finding.human_action)}`,
            "<details>",
            "<summary>\u5BF9\u7167\u8981\u6C42\u4E0E\u4F9D\u636E</summary>",
            "",
            `- **\u5E94\u8FBE\u5230\u7684\u8981\u6C42**\uFF1A${safeSection2(finding.expected)}`,
            `- **\u8981\u6C42\u6765\u6E90**\uFF1A${safeSection2(finding.source)}`,
            `- **\u673A\u5668\u8BB0\u5F55**\uFF1A${finding.severity}\uFF1Bblocking=${finding.blocking}`,
            "",
            "</details>"
          );
        }
        body2.push(
          "<details>",
          "<summary>\u67E5\u770B\u672C\u9879\u6838\u67E5\u8BB0\u5F55</summary>",
          "",
          `- **\u68C0\u67E5\u72B6\u6001**: ${item.status}`,
          `- **\u8BC1\u636E**: ${list2(item.evidence)}`,
          "",
          "</details>",
          ""
        );
      }
      if ((result2.incomplete_reasons || []).length) body2.push("**\u8FD8\u9700\u8865\u9F50\u6216\u786E\u8BA4**", list2(result2.incomplete_reasons), "");
      if (result2.suggestions.length) body2.push("**\u5176\u4ED6\u5EFA\u8BAE**", list2(result2.suggestions), "");
      body2.push("<details>", "<summary>\u5BA1\u67E5\u8303\u56F4\u3001\u7248\u672C\u4E0E\u6280\u672F\u8BB0\u5F55</summary>", "", safeSection2(result2.scope));
      if (result2.review_profile === "mixed") body2.push("#### \u76F8\u5173\u6280\u672F\u9644\u5F55", safeSection2(report.technical_appendix), "");
      body2.push(
        `- **\u5BA1\u67E5\u72B6\u6001**: ${reviewStatus2}`,
        `- **\u7ED3\u8BBA**: ${result2.conclusion}`,
        `- **\u662F\u5426\u5E94\u901A\u8FC7**: ${result2.should_pass ? "\u662F" : "\u5426"}`,
        `- **\u7EA2\u7EBF\u95EE\u9898**: ${list2(result2.red_lines)}`,
        "- **\u653E\u884C\u8BB0\u5F55**: manufacturing_release=false\u3002",
        "- **\u53D1\u5E03\u65B9\u5F0F**: CI \u6309\u7ED3\u6784\u5316\u7ED3\u679C\u751F\u6210\u5E76\u53D1\u5E03\u672C\u8BC4\u8BBA\u3002",
        "",
        "</details>",
        `<!-- code-review-profile:${result2.review_profile} -->`,
        ""
      );
      return body2.join("\n");
    }
    module2.exports = { renderDesign: renderDesign2 };
  }
});

// render_review_result.entry.cjs
var fs = require("node:fs");
var { ciAssessmentCapability, deadlineVerdictCapability, deterministicVerdictCapability, normalizeAndValidateResult } = require_review_result_contract();
var cliArgs = process.argv.slice(2);
var input = cliArgs[0];
var output = cliArgs[1];
var optionArgs = cliArgs.slice(2);
var allowedOptions = /* @__PURE__ */ new Set(["--ci-assessment", "--deadline-verdict", "--deterministic-verdict"]);
if (!input || !output || optionArgs.some((arg) => !allowedOptions.has(arg)) || new Set(optionArgs).size !== optionArgs.length) {
  console.error("Usage: render_review_result.js <review-result.json> <review-body.md> [--ci-assessment] [--deadline-verdict] [--deterministic-verdict]");
  process.exit(2);
}
var ciAssessmentEnabled = optionArgs.includes("--ci-assessment");
var deadlineVerdictEnabled = optionArgs.includes("--deadline-verdict");
var deterministicVerdictEnabled = optionArgs.includes("--deterministic-verdict");
if ((deadlineVerdictEnabled || deterministicVerdictEnabled) && !ciAssessmentEnabled) {
  console.error("ERROR: invalid code-review result: [VERDICT_REQUIRES_CI_ASSESSMENT] ci_assessment");
  process.exit(2);
}
function fail(error) {
  console.error(`ERROR: invalid code-review result: [${error.code}] ${error.field}`);
  process.exit(2);
}
if (ciAssessmentEnabled && ciAssessmentCapability !== "ci-review-assessment/v1") {
  fail({ code: "CI_ASSESSMENT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}
if (deadlineVerdictEnabled && deadlineVerdictCapability !== "deadline-review-verdict/v1") {
  fail({ code: "DEADLINE_VERDICT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}
if (deterministicVerdictEnabled && deterministicVerdictCapability !== "deterministic-review-verdict/v1") {
  fail({ code: "DETERMINISTIC_VERDICT_CAPABILITY_UNAVAILABLE", field: "ci_assessment" });
}
var inputResult;
try {
  inputResult = JSON.parse(fs.readFileSync(input, "utf8"));
} catch (_) {
  fail({ code: "RESULT_JSON_INVALID", field: "$" });
}
var validation = normalizeAndValidateResult(inputResult, { ciAssessmentEnabled, deadlineVerdictEnabled, deterministicVerdictEnabled });
if (!validation.ok) fail(validation.error);
var result = validation.result;
var normalizedScore = typeof result.score === "number" ? `${result.score}/10` : result.score;
var incompleteReasons = result.incomplete_reasons === void 0 ? [] : result.incomplete_reasons;
var usesDesignFields = result.review_profile !== void 0 && result.review_profile !== "technical";
var reviewStatus = ciAssessmentEnabled && !result.ci_assessment.required_review_complete ? result.should_pass ? "partial" : "incomplete" : result.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" ? "incomplete" : "complete";
var designReport = null;
var renderDesign;
if (usesDesignFields) {
  const design = require_design_review_report();
  designReport = result.design_review;
  renderDesign = design.renderDesign;
}
var allowedTddLevels = /* @__PURE__ */ new Set(["T0", "T1", "T2", "T3", "T4", "N/A", "UNVERIFIED"]);
var allowedTddApplicability = /* @__PURE__ */ new Set(["applicable", "not_applicable", "unknown"]);
var blockerStageLabels = /* @__PURE__ */ new Map([
  ["source_semantics", "\u6E90\u7801\u8BED\u4E49"],
  ["current_security", "\u5F53\u524D\u5B89\u5168/\u914D\u7F6E"],
  ["l3_release", "\u90E8\u7F72\u540E L3 \u9A8C\u6536"],
  ["product_baseline", "\u6574\u673A/\u6574\u4EA7\u54C1\u57FA\u7EBF"]
]);
var maxTddSummaryChars = 2e3;
var maxTddListItems = 20;
var maxTddItemChars = 1e3;
function unverifiedTddAssessment(reason) {
  return {
    level: "UNVERIFIED",
    applicability: "unknown",
    summary: "TDD assessment \u672A\u80FD\u5F62\u6210\u53EF\u4FE1\u7B49\u7EA7\uFF1BReview \u4ECD\u6309\u975E\u95E8\u7981\u65B9\u5F0F\u7EE7\u7EED\u3002",
    evidence: [],
    gaps: [reason]
  };
}
function isTextArray(values) {
  return Array.isArray(values) && values.length <= maxTddListItems && values.every(
    (value) => typeof value === "string" && value.trim() && value.length <= maxTddItemChars
  );
}
function normalizeTddAssessment() {
  if (result.tdd_assessment === void 0) {
    const reason = result.schema_version === "1.0" ? "legacy schema 1.0 result \u672A\u63D0\u4F9B TDD assessment\u3002" : "schema 1.1 result \u672A\u63D0\u4F9B tdd_assessment\u3002";
    return unverifiedTddAssessment(reason);
  }
  const assessment = result.tdd_assessment;
  if (!assessment || typeof assessment !== "object" || Array.isArray(assessment)) {
    return unverifiedTddAssessment("tdd_assessment \u4E0D\u662F object\u3002");
  }
  if (!allowedTddLevels.has(assessment.level)) {
    return unverifiedTddAssessment("tdd_assessment.level \u4E0D\u53D7\u652F\u6301\u3002");
  }
  if (!allowedTddApplicability.has(assessment.applicability)) {
    return unverifiedTddAssessment("tdd_assessment.applicability \u4E0D\u53D7\u652F\u6301\u3002");
  }
  if (typeof assessment.summary !== "string" || !assessment.summary.trim() || assessment.summary.length > maxTddSummaryChars) {
    return unverifiedTddAssessment("tdd_assessment.summary \u7F3A\u5931\u6216\u8D85\u9650\u3002");
  }
  if (!isTextArray(assessment.evidence) || !isTextArray(assessment.gaps)) {
    return unverifiedTddAssessment("tdd_assessment evidence/gaps \u683C\u5F0F\u65E0\u6548\u3002");
  }
  if (assessment.level !== "UNVERIFIED" && assessment.evidence.length === 0) {
    return unverifiedTddAssessment(`TDD level ${assessment.level} \u7F3A\u5C11\u53EF\u5B9A\u4F4D evidence\u3002`);
  }
  if (assessment.level === "N/A" && assessment.applicability !== "not_applicable") {
    return unverifiedTddAssessment("TDD level N/A \u4E0E applicability \u4E0D\u4E00\u81F4\u3002");
  }
  if (assessment.applicability === "not_applicable" && assessment.level !== "N/A") {
    return unverifiedTddAssessment("applicability=not_applicable \u4E0E TDD level \u4E0D\u4E00\u81F4\u3002");
  }
  if (assessment.level === "UNVERIFIED" && assessment.applicability === "not_applicable") {
    return unverifiedTddAssessment("TDD level UNVERIFIED \u4E0D\u80FD\u5BF9\u5E94 applicability=not_applicable\u3002");
  }
  if (assessment.applicability === "unknown" && assessment.level !== "UNVERIFIED") {
    return unverifiedTddAssessment("applicability=unknown \u4E0E TDD level \u4E0D\u4E00\u81F4\u3002");
  }
  if (/^T[0-4]$/.test(assessment.level) && assessment.applicability !== "applicable") {
    return unverifiedTddAssessment(`TDD level ${assessment.level} \u4E0E applicability \u4E0D\u4E00\u81F4\u3002`);
  }
  return {
    level: assessment.level,
    applicability: assessment.applicability,
    summary: assessment.summary.trim(),
    evidence: assessment.evidence.map((value) => value.trim()),
    gaps: assessment.gaps.map((value) => value.trim())
  };
}
var tddAssessment = normalizeTddAssessment();
var tddSignal = Buffer.from(JSON.stringify(tddAssessment), "utf8").toString("base64url");
function safeSection(value) {
  const lineSeparator = ciAssessmentEnabled ? /\r\n?|\n/ : "\n";
  return value.trim().replace(/<!--\s*code-review-tdd-assessment\s*:/gi, "&lt;!-- code-review-tdd-assessment:").replace(/<!--\s*code-review-profile\s*:/gi, "&lt;!-- code-review-profile:").replace(/^[ \t]{0,3}#{1,6}(\s+)/gm, "####$1").split(lineSeparator).map((line) => {
    const legacySafeLine = line.replace(/^([\s\u0085]*[-*]?[\s\u0085]*\**(?:结论|评分|是否应通过|红线问题|建议改进)\**[\s\u0085]*[:：])/, "> $1");
    if (!ciAssessmentEnabled) return legacySafeLine;
    return legacySafeLine.replace(/^([\s\u0085]*[-*]?[\s\u0085]*\**(?:必要审查完整|阻断性审查缺口)\**[\s\u0085]*[:：])/, "> $1").replace(/^([\s\u0085]*[-*]?[\s\u0085]*\*\*CI 审查完整性\*\*(?:[\s\u0085]*[:：]|[\s\u0085]*$))/, "> $1");
  }).join("\n");
}
function list(values) {
  if (values.length === 0) return "\u65E0";
  return values.map((value, index) => `${index + 1}. ${safeSection(value)}`).join("\n");
}
function detailList(label, values) {
  if (values.length === 0) return `- **${label}**: \u65E0`;
  return [
    `- **${label}**:`,
    ...values.map((value, index) => `  ${index + 1}. ${safeSection(value)}`)
  ].join("\n");
}
var tddSection = [
  "**TDD Level\uFF08\u89C2\u6D4B\u9879\uFF0C\u4E0D\u53C2\u4E0E\u95E8\u7981\uFF09**",
  `- **Level**: ${tddAssessment.level}`,
  `- **\u9002\u7528\u6027**: ${tddAssessment.applicability}`,
  `- **\u6458\u8981**: ${safeSection(tddAssessment.summary)}`,
  detailList("\u8BC1\u636E", tddAssessment.evidence),
  detailList("\u7F3A\u53E3", tddAssessment.gaps)
].join("\n");
function renderCiAssessmentSummary(assessment) {
  const blockingChecks = assessment.remaining_checks.filter((check) => check.blocking);
  const lines = [
    "**CI \u5BA1\u67E5\u5B8C\u6574\u6027**",
    `- **\u5FC5\u8981\u5BA1\u67E5\u5B8C\u6574**: ${assessment.required_review_complete ? "\u662F" : "\u5426"}`,
    blockingChecks.length > 0 ? `- **\u963B\u65AD\u6027\u5BA1\u67E5\u7F3A\u53E3**: ${blockingChecks.length} \u9879` : assessment.required_review_complete ? "- **\u963B\u65AD\u6027\u5BA1\u67E5\u7F3A\u53E3**: 0 \u9879\uFF08\u5FC5\u8981\u5BA1\u67E5\u5B8C\u6574\uFF09" : "- **\u963B\u65AD\u6027\u5BA1\u67E5\u7F3A\u53E3**: \u672A\u7EC6\u5316\uFF08\u5BA1\u67E5\u4ECD\u672A\u5B8C\u6210\uFF1B\u5F53\u524D\u6CA1\u6709\u963B\u65AD\u660E\u7EC6\uFF0C\u4E0D\u8868\u793A\u7F3A\u53E3\u4E3A\u96F6\uFF09"
  ];
  if (blockingChecks.length > 0) {
    lines.push(...blockingChecks.map((check, index) => {
      const proof = check.changed_path === void 0 ? "" : [
        `\u53D8\u66F4\u8DEF\u5F84\uFF1A${check.changed_path}`,
        `\u672A\u51B3\u95EE\u9898\uFF1A${check.unresolved_question}`,
        `required_by\uFF1A${check.required_by}`,
        `\u56FA\u5B9A\u8BC1\u636E\uFF1A${check.fixed_evidence}`,
        `\u89E3\u9664\u6761\u4EF6\uFF1A${check.clearance_condition}`,
        `\u9636\u6BB5\uFF1A${blockerStageLabels.get(check.stage) || check.stage}`
      ].map(safeSection).join("\uFF1B");
      return `  ${index + 1}. \u5F85\u6838\u9A8C\u4E8B\u9879\u53CA\u89E3\u9664\u6761\u4EF6\uFF1A${safeSection(check.description)}\uFF1B\u5FC5\u8981\u6027\u4F9D\u636E\uFF1A${safeSection(check.basis)}` + (proof ? `\uFF1B\u963B\u65AD\u8BC1\u636E\uFF1A${proof}` : "");
    }));
  }
  if (result.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210") {
    lines.push(result.red_lines.length === 0 ? "- **\u8BF4\u660E**: \u7EA2\u7EBF\u95EE\u9898\u201C\u65E0\u201D\u4EC5\u8868\u793A\u5F53\u524D\u672A\u786E\u8BA4\u7EA2\u7EBF\uFF0C\u4E0D\u4EE3\u8868\u5FC5\u8981\u5BA1\u67E5\u5B8C\u6574\u3002" : "- **\u8BF4\u660E**: \u7EA2\u7EBF\u53D1\u73B0\u4E0E\u5FC5\u8981\u5BA1\u67E5\u7F3A\u53E3\u5206\u522B\u8BB0\u5F55\uFF0C\u53EF\u4EE5\u5E76\u5B58\u3002");
  }
  return lines;
}
var ciAssessmentSummary = ciAssessmentEnabled ? renderCiAssessmentSummary(result.ci_assessment) : [];
var body = designReport ? renderDesign(result, designReport, safeSection, ciAssessmentSummary) : [
  "### 1. \u8303\u56F4\uFF08Scope\uFF09",
  safeSection(result.scope),
  "",
  "### 2. \u6587\u6863\u89C4\u8303",
  safeSection(result.documentation),
  "",
  "### 3. \u5185\u5BB9\u8D28\u91CF",
  safeSection(result.quality),
  "",
  tddSection,
  "",
  "### 4. \u7AEF\u5230\u7AEF\u4E00\u81F4\u6027",
  safeSection(result.e2e),
  "",
  "### 5. \u603B\u7ED3",
  `- **\u5BA1\u67E5\u72B6\u6001**: ${reviewStatus}`,
  `- **\u7ED3\u8BBA**: ${result.conclusion}`,
  `- **\u8BC4\u5206**: ${normalizedScore}`,
  `- **\u662F\u5426\u5E94\u901A\u8FC7**: ${result.should_pass ? "\u662F" : result.conclusion === "\u5BA1\u67E5\u672A\u5B8C\u6210" ? "\u5426\uFF08\u5BA1\u67E5\u672A\u5B8C\u6210\uFF0C\u6682\u4E0D\u53EF\u5408\u5E76\uFF09" : "\u5426"}`,
  `- **TDD Level\uFF08\u89C2\u6D4B\u9879\uFF0C\u4E0D\u53C2\u4E0E\u95E8\u7981\uFF09**: ${tddAssessment.level}`,
  `- **\u7EA2\u7EBF\u95EE\u9898**: ${list(result.red_lines)}`,
  `- **\u672A\u5B8C\u6210\u539F\u56E0**: ${list(incompleteReasons)}`,
  ...ciAssessmentSummary.length > 0 ? ["", ...ciAssessmentSummary] : [],
  `- **\u5EFA\u8BAE\u6539\u8FDB**: ${list(result.suggestions)}`,
  "- **\u6267\u884C\u65B9\u5F0F**: CI \u5728 Agent \u9000\u51FA\u540E\u6309\u7ED3\u6784\u5316\u7ED3\u679C\u786E\u5B9A\u6027\u6E32\u67D3\u5E76\u53D1\u5E03\u672C\u8BC4\u8BBA\u3002",
  "",
  `<!-- code-review-tdd-assessment:v1 ${tddSignal} -->`,
  ""
].join("\n");
function renderCiAssessmentFooter(assessment) {
  const nonBlockingChecks = assessment.remaining_checks.filter((check) => !check.blocking);
  const remainingChecks = nonBlockingChecks.length === 0 ? assessment.required_review_complete && assessment.remaining_checks.length === 0 ? "- **\u5C1A\u4F59\u68C0\u67E5**: \u65E0" : "- **\u975E\u963B\u65AD\u5C1A\u4F59\u68C0\u67E5**: \u65E0" : [
    "- **\u975E\u963B\u65AD\u5C1A\u4F59\u68C0\u67E5**:",
    ...nonBlockingChecks.map((check, index) => `  ${index + 1}. ${safeSection(check.description)}\uFF1B\u4F9D\u636E\uFF1A${safeSection(check.basis)}`)
  ].join("\n");
  return [
    "#### CI \u5BA1\u67E5\u8BC4\u4F30",
    detailList("\u5DF2\u5BA1\u67E5\u8303\u56F4", assessment.reviewed_scope),
    remainingChecks
  ].join("\n");
}
var renderedBody = ciAssessmentEnabled ? `${body.trimEnd()}

${renderCiAssessmentFooter(result.ci_assessment)}
` : body;
fs.writeFileSync(output, renderedBody, "utf8");
console.log(`rendered_review_body=${output}`);
