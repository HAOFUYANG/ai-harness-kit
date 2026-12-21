# 单元测试规范

## TEST-001: 技术栈与依赖

单元测试必须使用 JUnit 5 + Mockito。

```xml
<dependency>
    <groupId>org.junit.jupiter</groupId>
    <artifactId>junit-jupiter</artifactId>
    <scope>test</scope>
</dependency>
<dependency>
    <groupId>org.mockito</groupId>
    <artifactId>mockito-core</artifactId>
    <version>3.12.4</version>
    <scope>test</scope>
</dependency>
<dependency>
    <groupId>org.mockito</groupId>
    <artifactId>mockito-junit-jupiter</artifactId>
    <version>3.12.4</version>
    <scope>test</scope>
</dependency>
```

版本由父POM `parent-standard` 统一管理，子模块无需指定version。若父POM未包含Mockito，则手动引入 `mockito-core` 和 `mockito-junit-jupiter`，版本统一为 `3.12.4`。

## TEST-002: 测试类命名与位置

| 规则         | 格式                                | 示例                                                         |
| ------------ | ----------------------------------- | ------------------------------------------------------------ |
| 测试类名     | `{被测类}Test`                      | `UserServiceImplTest`                                        |
| 测试文件位置 | 与被测类同包，在 `src/test/java` 下 | `src/test/java/com/example/demo/nominal/account/service/UserServiceImplTest.java` |
| 测试方法名   | `should_{预期行为}_when_{条件}`     | `should_throwException_when_userNotFound`                    |

```
src/main/java/com.example.demo.nominal.account.service/
    XxxServiceImpl.java
src/test/java/com.example.demo.nominal.account.service/
    XxxServiceImplTest.java
```

## TEST-003: 测试类结构

```java
@ExtendWith(MockitoExtension.class)
class XxxServiceImplTest {

    @InjectMocks
    private XxxServiceImpl xxxService;

    @Mock
    private XxxMapper xxxMapper;

    @Mock
    private OutApi outApi;

    // 测试方法...
}
```

| 注解                                  | 用途         | 说明                                        |
| ------------------------------------- | ------------ | ------------------------------------------- |
| `@ExtendWith(MockitoExtension.class)` | 测试类初始化 | 禁止使用JUnit 4的`@RunWith`                 |
| `@Mock`                               | Mock依赖     | 替代 `Mockito.mock()`，声明在被测类的依赖上 |
| `@InjectMocks`                        | 被测对象     | 自动注入 `@Mock` 声明的依赖                 |

Mock `@RpcClient` 外部接口时，同样使用 `@Mock`：

```java
// ✅ 正确：Mock外部RPC接口
@Mock
private UserOutApi userOutApi;

// ❌ 错误：Mock被测对象自身
@Mock
private XxxServiceImpl xxxService;
```

## TEST-004: Mock与断言规范

```java
// ✅ 正确：Mock返回值
when(xxxMapper.selectById(1L)).thenReturn(xxxModel);

// ✅ 正确：Mock抛异常
when(xxxMapper.selectById(1L)).thenThrow(new RuntimeException("db error"));

// ✅ 正确：Mock void方法
doNothing().when(xxxMapper).insert(any(XxxModel.class));

// ✅ 正确：断言
assertEquals("张三", result.getUsername());
assertTrue(xxxList.size() > 0);
assertThrows(BizException.class, () -> xxxService.getXxx(null));

// ✅ 正确：验证交互
verify(xxxMapper, times(1)).selectById(1L);
verify(xxxMapper, never()).deleteById(anyLong());

// ✅ 正确：验证BizException错误码
BizException ex = assertThrows(BizException.class,
    () -> xxxService.getXxx(null));
assertEquals("USR00000ATL0001", ex.getErrorCode());

// ❌ 错误：使用JUnit 4断言
import org.junit.Assert;          // 禁止
Assert.assertEquals(expected, actual);  // 禁止

// ❌ 错误：Mock被测对象自身的方法
@Mock
private XxxServiceImpl xxxService;  // 禁止，被测对象不能用@Mock

// ❌ 错误：不验证返回值直接调用方法
xxxService.getXxx(1L);  // 缺少断言，测试无意义
```

## TEST-005: 测试覆盖范围

### 必须覆盖

| 场景       | 说明                             | 示例                              |
| ---------- | -------------------------------- | --------------------------------- |
| 正常路径   | 主业务流程正确执行               | 查询返回正确结果                  |
| 边界条件   | 空值、零值、边界值               | 参数为null                        |
| 异常路径   | 依赖抛异常时的处理               | Mapper查询失败、RPC调用超时       |
| 业务分支   | 条件判断的每个分支               | 状态为ACTIVE/INACTIVE各走不同分支 |
| 错误码验证 | BizException的errorCode和message | 验证错误码符合枚举定义            |

### 不需要覆盖

| 场景               | 说明                  |
| ------------------ | --------------------- |
| Getter/Setter      | Lombok生成的方法      |
| 纯DTO/Model/Entity | 无逻辑的数据类        |
| 框架配置类         | Spring Boot自动配置   |
| Converter          | MapStruct生成的实现类 |

## TEST-006: 禁止事项

| 禁止                               | 原因                           | 正确做法                              |
| ---------------------------------- | ------------------------------ | ------------------------------------- |
| 连接真实数据库                     | 单元测试必须隔离外部依赖       | Mock Mapper层                         |
| 调用真实外部服务                   | 不可控、不稳定                 | Mock @RpcClient接口                   |
| 使用 `@SpringBootTest`             | 启动Spring上下文属于集成测试   | `@ExtendWith(MockitoExtension.class)` |
| 测试方法间共享可变状态             | 执行顺序不可控，易产生偶发失败 | 每个测试方法独立准备数据              |
| 使用 `System.out.println` 替代断言 | 无法自动判定通过/失败          | 使用 `assert*` 系列断言               |
| Mock私有方法                       | 破坏封装，说明设计有问题       | 重构为可Mock的protected/public方法    |
| 使用JUnit 4注解                    | 项目统一JUnit 5                | `@Test` 来自 `org.junit.jupiter.api`  |
| 使用Slf4j打印测试日志              | 自研框架B严禁Slf4j             |                                       |

---

## 测试准入与覆盖检查

单元测试写法见上文；以下为研发/评审/发布准入的补充检查项（含接口与集成测试）。检查字段与优先级见 [README](README.md#检查使用说明)。

| 编号     | 优先级 | 检查项                                                       | 检查方法                                     | 合格标准                                             | 证据材料                |
| -------- | ------ | ------------------------------------------------------------ | -------------------------------------------- | ---------------------------------------------------- | ----------------------- |
| TEST-007 | P0     | 新增或修改核心业务逻辑必须补充单元测试。                     | 检查测试代码和覆盖范围。                     | 正常路径、异常路径、边界条件均有测试。               | 单元测试代码、CI 结果。 |
| TEST-008 | P0     | 数据库访问逻辑必须至少覆盖关键查询和关键写入场景。           | 执行 Repository/Mapper 测试或集成测试。      | SQL 条件、分页、排序、唯一冲突、事务回滚行为可验证。 | 测试代码、测试报告。    |
| TEST-009 | P0     | 对外接口必须有接口测试或集成测试，覆盖参数校验、权限、成功和失败响应。 | 执行 MockMvc、RestAssured 或接口自动化测试。 | 接口行为与文档一致。                                 | 接口测试报告。          |
| TEST-010 | P1     | 涉及并发、幂等、状态流转的逻辑必须有专项测试。               | 检查并发测试或场景测试。                     | 重复请求、并发请求、乱序请求下结果正确。             | 并发测试记录。          |
| TEST-011 | P1     | Bug 修复必须补充回归测试，防止同类问题再次出现。             | 检查缺陷关联测试。                           | 修复前测试失败，修复后测试通过。                     | Bug 单、测试用例。      |
| TEST-012 | P1     | 测试数据必须可重复构造和清理，不依赖个人本地数据库状态。     | 检查测试初始化和清理逻辑。                   | 测试可在 CI 环境稳定运行。                           | 测试配置、CI 结果。     |
| TEST-013 | P2     | 覆盖率应设置最低门槛，核心模块覆盖率应高于普通模块。         | 检查覆盖率报告。                             | 覆盖率低于门槛时需补测或说明原因。                   | 覆盖率报告。            |